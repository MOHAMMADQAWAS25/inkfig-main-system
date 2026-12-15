from datetime import UTC, datetime
from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.exhibition_repository import SqlAlchemyExhibitionRepository
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository
from src.interface.dependencies.works import get_work_service
from src.main import create_app


def test_gallery_wall_response_is_not_cached_or_routed_as_a_work_id() -> None:
    app = create_app()
    service = AsyncMock()
    service.gallery_wall.return_value = []
    app.dependency_overrides[get_work_service] = lambda: service
    response = TestClient(app).get("/api/v1/works/most-liked")
    assert response.status_code == 200 and response.json() == []
    assert "no-store" in response.headers["cache-control"]
    service.gallery_wall.assert_awaited_once_with()


@pytest.mark.asyncio
async def test_gallery_wall_only_returns_small_public_and_marked_sizes() -> None:
    session = MagicMock(spec=AsyncSession)
    storage = MagicMock(spec=R2VideoWorkStorage)
    storage.exhibition_media_url.side_effect = lambda key: "/signed/" + key
    result = MagicMock()
    session.execute = AsyncMock(return_value=result)
    result.mappings.return_value = [
        dict(work_id=UUID(int=i), storage_path="original.jpg", title="Work",
                     artist_name="Artist", like_count=10-i, delivery_prefix=prefix,
                     media={"width": 960, "height": 800, "sizes": [
                         {"w": 960, "url": "/large"}, {"w": 236, "url": "/small"}]})
        for i, prefix in enumerate(("__regular__", "marked/previews", "", "unavailable"))
    ]
    items = await SqlAlchemyWorkRepository(session, storage).list_gallery_wall(6)
    assert session.execute.call_args.args[1] == {"limit": 6, "watermarks_available": True}
    assert len(items) == 2
    assert [s.url for s in items[0].sizes] == ["/small"]
    assert items[1].sizes and all(s.url.startswith("/signed/marked/previews/") and s.w <= 640
                                  for s in items[1].sizes)


@pytest.mark.asyncio
@pytest.mark.parametrize("prefix, widths", [("marked/previews", [236, 360]), ("marked", []), ("", [])])
async def test_only_existing_marked_previews_are_listed(prefix: str, widths: list[int]) -> None:
    session = MagicMock(spec=AsyncSession)
    session.scalar.return_value = False
    storage = MagicMock(spec=R2VideoWorkStorage)
    storage.exhibition_media_url.side_effect = lambda key: "/signed/" + key
    storage.profile_avatar_url.return_value = None
    repo = SqlAlchemyExhibitionRepository(cast(AsyncSession, session), storage, storage)
    result = MagicMock()
    session.execute = AsyncMock(return_value=result)
    now = datetime.now(UTC)
    row = {
        "work_id": UUID(int=1), "storage_path": "original.jpg", "avatar_object_path": None,
        "artist_name": "Artist", "title": "Title", "type_name_en": "Art", "type_name_ar": "Art",
        "media": {"width": 360, "sizes": [{"w": 236, "url": "/unmarked"}]},
        "watermark_prefix": prefix, "rank": 1, "average": 4, "vote_count": 1,
        "leaderboard_score": 4, "total": 1, "started": True, "fetched_at": now, "voting_open": True,
        "submission_id": UUID(int=2), "user_id": UUID(int=3), "upload_exhibition_id": UUID(int=4),
        "description": "Artwork", "status": "approved", "created_at": now, "rejection_reason": None,
    }
    result.mappings.return_value.all.return_value = [row]
    leaderboard = await repo.leaderboard(UUID(int=4), 20, 0)
    submissions = await repo.submissions(UUID(int=4), None, "public", 20, 0)
    for item in [leaderboard["items"][0], submissions[0].model_dump(mode="json")]:
        sizes = item["preview_sizes"] or []
        assert [size["w"] for size in sizes] == widths
        assert all(size["url"].startswith("/signed/marked/previews/") for size in sizes)
        assert "/unmarked" not in str(item)
    assert session.execute.await_count == 2
    storage.work_image_url.assert_not_called()


def test_banner_variant_sql_is_opt_in_for_supabase() -> None:
    banners = SupabaseWorkStorage("https://example.test", "unused", "exhibition-banners")
    session = MagicMock(spec=AsyncSession)
    session.scalar.return_value = False
    assert SqlAlchemyExhibitionRepository(session, banners, banners)._banner_columns() == ""
    repo = SqlAlchemyExhibitionRepository(session, banners, banners, banner_variants=True)
    assert "exhibition-banners" in repo._banner_columns()
