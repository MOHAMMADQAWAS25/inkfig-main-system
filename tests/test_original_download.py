from typing import cast
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.app.services.work_service import WorkService
from src.entities.repositories.works import WorkRepository, WorkStorage
from src.entities.work_video_rules import R2_PUBLISHED_BUCKET
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.interface.api.routes.works import router
from src.interface.dependencies.authentication import (
    AuthenticatedPrincipal,
    get_optional_principal,
)
from src.interface.dependencies.works import get_work_service


def test_download_route_checks_owner_before_signing_original() -> None:
    owner, stranger, work = uuid4(), uuid4(), uuid4()
    repository = Mock()
    repository.published_original_path = AsyncMock(
        side_effect=lambda work_id, owner_id: ("owner/original.png", "works")
        if (work_id, owner_id) == (work, owner) else None,
    )
    storage = Mock()
    storage.create_original_download = AsyncMock(return_value="https://storage.test/original")
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_work_service] = lambda: WorkService(
        cast(WorkRepository, repository), cast(WorkStorage, storage), "works",
    )
    path = f"/works/{work}/original-download"
    with TestClient(app) as client:
        app.dependency_overrides[get_optional_principal] = lambda: None
        assert client.get(path).status_code == 401
        app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
            stranger, "admin", frozenset({"system.manage"}),
        )
        assert client.get(path).status_code == 404
        storage.create_original_download.assert_not_awaited()
        app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
            owner, "user", frozenset(),
        )
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert response.json() == {"download_url": "https://storage.test/original"}
        storage.create_original_download.assert_awaited_once_with("owner/original.png")


@pytest.mark.asyncio
async def test_r2_signs_published_video_source(monkeypatch: pytest.MonkeyPatch) -> None:
    storage = R2VideoWorkStorage(Settings(_env_file=None))  # type: ignore[call-arg]
    client = Mock()
    client.generate_presigned_url.return_value = "https://storage.test/video"
    monkeypatch.setattr(storage, "_client", lambda: client)
    path = "r2-video/owner/work.mp4"
    assert await storage.create_original_download(path) == "https://storage.test/video"
    client.generate_presigned_url.assert_called_once_with(
        "get_object",
        Params={
            "Bucket": R2_PUBLISHED_BUCKET,
            "Key": path,
            "ResponseContentDisposition": "attachment",
        },
        ExpiresIn=60,
    )
