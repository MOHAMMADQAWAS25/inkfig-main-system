"""Offline contract tests. No storage credentials or database server required."""
from contextlib import nullcontext
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession

from scripts.backfill_video_durations import Source, original, store_duration
from src.entities.dto.content_review import CONTENT_REVIEW_BUCKET
from src.entities.dto.video_screening import VideoReviewMatch, VideoScreeningCheckpoint
from src.entities.exceptions.works import InvalidWorkVideoError
from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, R2_STAGING_BUCKET
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.work_video import read_video_duration_ms
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository


def test_duration_migration_preserves_visible_works_predicate_and_security() -> None:
    migrations = Path(__file__).resolve().parents[1] / "migrations"
    original_sql = next(migrations.glob("*_030_*.sql")).read_text()
    duration_sql = next(migrations.glob("*_040_*.sql")).read_text()
    assert duration_sql.endswith(original_sql[original_sql.index("create or replace view"):])
    assert "video_duration_ms > 0" in duration_sql


def test_metadata_probe_rejects_invalid_media() -> None:
    with pytest.raises(InvalidWorkVideoError):
        read_video_duration_ms(b"not a video", "video/mp4")


@pytest.mark.asyncio
@pytest.mark.parametrize(("bucket", "method"), [
    (R2_PUBLISHED_BUCKET, "read_published_source"),
    (R2_STAGING_BUCKET, "read_review_source"),
    (R2_STAGING_BUCKET, "read_private_source"),
    ("works", "download_image"),
    (CONTENT_REVIEW_BUCKET, "private"),
])
async def test_backfill_uses_original_in_correct_bucket(bucket: str, method: str) -> None:
    storage = AsyncMock(spec=R2VideoWorkStorage)
    review = AsyncMock()
    path = ("r2-video/" if method.startswith("read_") else "") + "original.mp4"
    source = Source(uuid4(), path, bucket, "video/mp4", "draft" if method == "read_review_source" else "published")
    reader = review.download_image if method == "private" else getattr(storage, method)
    reader.return_value = b"source"
    assert await original(source, storage, review, "works") == b"source"
    reader.assert_awaited_once_with(path)


@pytest.mark.asyncio
async def test_duration_update_is_conditional_and_repeatable() -> None:
    engine = create_engine("sqlite://")
    with engine.begin() as db:
        db.execute(text("attach database ':memory:' as public"))
        db.execute(text("create table public.works (work_id, storage_path, storage_bucket, mime_type, status, video_duration_ms)"))
        db.execute(text("create table public.work_content_reviews (work_id, scope, status)"))
        source = Source(uuid4(), "clip.mp4", "works", "video/mp4", "published")
        db.execute(text("insert into public.works values (:id,'clip.mp4','works','video/mp4','draft',null)"),
                   {"id": str(source.work_id)})

        async def scalar(statement: Any, params: dict[str, Any]) -> Any:
            return db.scalar(statement, {**params, "id": str(params["id"])})

        session = MagicMock(spec=AsyncSession)
        session.begin.return_value = nullcontext()
        session.scalar = scalar
        assert not await store_duration(session, source, 12345)
        db.execute(text("update public.works set status='published'"))
        assert await store_duration(session, source, 12345)
        assert not await store_duration(session, source, 2000)
        assert db.scalar(text("select video_duration_ms from public.works")) == 12345


@pytest.mark.asyncio
async def test_flagged_upload_keeps_duration_on_private_draft() -> None:
    session = AsyncMock(spec=AsyncSession)
    work = MagicMock(status="draft", upload_exhibition_id=None)
    repo = SqlAlchemyWorkRepository(session, AsyncMock())
    checkpoint = VideoScreeningCheckpoint([0.2], VideoReviewMatch(0, 0.7, "test"), 12345)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(repo, "_lock_upload", AsyncMock(return_value=work))
        patch.setattr(repo, "_owns_video_claim", AsyncMock(return_value=True))
        patch.setattr(repo, "_record_video_match", AsyncMock())
        patch.setattr(repo, "_write_embedding", AsyncMock())
        assert await repo.hold_screened_video(uuid4(), uuid4(), uuid4(), "model", checkpoint,
                                              R2_STAGING_BUCKET, 12345)
    assert work.status == "draft"
    assert work.video_duration_ms == 12345
    assert work.storage_bucket == R2_STAGING_BUCKET
