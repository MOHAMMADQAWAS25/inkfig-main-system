from io import BytesIO
from typing import cast
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from src.app.services.work_service import WorkService
from src.entities.repositories.works import ReviewVideoStorage, WorkRepository, WorkStorage
from src.infrastructure.integrations.work_media import review_thumbnail
from src.interface.api.routes.works import router
from src.interface.dependencies.authentication import AuthenticatedPrincipal, get_optional_principal
from src.interface.dependencies.works import get_work_service


def test_review_thumbnail_is_reviewer_only_private_and_checks_state_each_time() -> None:
    work = uuid4()
    repo, public, private, video = Mock(), Mock(), Mock(), Mock()
    repo.pending_review_path = AsyncMock(return_value="artist/held.jpg")
    buf = BytesIO()
    Image.new("RGB", (800, 400)).save(buf, "JPEG")
    private.download_image = AsyncMock(return_value=buf.getvalue())
    video.read_review_poster = AsyncMock(return_value=buf.getvalue())
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_work_service] = lambda: WorkService(
        cast(WorkRepository, repo), cast(WorkStorage, public), "works",
        review_storage=cast(WorkStorage, private), review_videos=cast(ReviewVideoStorage, video),
        thumbnail_renderer=review_thumbnail,
    )
    path = f"/works/content-review/{work}/thumbnail"
    with TestClient(app) as client:
        app.dependency_overrides[get_optional_principal] = lambda: None
        assert client.get(path).status_code == 401
        app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
            uuid4(), "user", frozenset({"reports.create"}),
        )
        assert client.get(path).status_code == 403
        repo.pending_review_path.assert_not_awaited()
        app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
            uuid4(), "admin", frozenset({"reports.manage"}),
        )
        result = client.get(path)
        assert result.status_code == 200
        assert result.headers["cache-control"] == "private, no-store"
        assert result.headers["content-type"] == "image/webp"
        with Image.open(BytesIO(result.content)) as thumb:
            assert thumb.size == (192, 96)
            assert not thumb.getexif()
        private.download_image.assert_awaited_once_with("artist/held.jpg")
        repo.pending_review_path.return_value = "r2-video/artist/held.mp4"
        assert client.get(path).status_code == 200
        video.read_review_poster.assert_awaited_once_with("r2-video/artist/held.mp4")
        repo.pending_review_path.return_value = None
        assert client.get(path).status_code == 404
        private.download_image.assert_awaited_once()
        assert not public.method_calls
