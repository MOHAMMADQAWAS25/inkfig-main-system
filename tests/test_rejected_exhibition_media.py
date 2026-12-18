from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.exhibitions import ExhibitionError, ReviewInput
from src.entities.work_video_rules import R2_STAGING_BUCKET
from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.infrastructure.integrations.r2_objects import PRIVATE
from src.infrastructure.repositories import rejected_media
from src.infrastructure.repositories.exhibition_media import private_submission_media


def test_only_explicit_opt_in_with_reason_can_delete() -> None:
    assert not ReviewInput(status="rejected", allow_resubmission=True, reason="Reason").delete_media
    with pytest.raises(ValidationError):
        ReviewInput(status="approved", delete_media=True)
    with pytest.raises(ValidationError):
        ReviewInput(status="rejected", allow_resubmission=True, delete_media=True, reason="  ")
    with pytest.raises(ValidationError):
        ReviewInput.model_validate(dict(status="rejected", allow_resubmission=True, delete_media="true", reason="test"))


@pytest.mark.asyncio
async def test_rejection_checks_private_ownership_before_scheduling() -> None:
    db = AsyncMock(spec=AsyncSession)
    result = MagicMock()
    db.execute.return_value = result
    storage = MagicMock(spec=R2ImageStorage)
    owner, work, eid, sid = uuid4(), uuid4(), uuid4(), uuid4()
    row = dict(work_id=work, owner_user_id=owner, storage_bucket="works-review",
               storage_path=f"{owner}/{work}.gif")
    for invalid in (None, dict(row, storage_bucket="works"), dict(row, storage_path=f"{owner}/{uuid4()}.jpg")):
        result.mappings.return_value.first.return_value = invalid
        with pytest.raises(ExhibitionError):
            await rejected_media.enqueue(db, storage, eid, sid)
    assert db.execute.await_count == 3
    result.mappings.return_value.first.return_value = row
    await rejected_media.enqueue(db, storage, eid, sid)
    sql = " ".join(str(c.args[0]) for c in db.execute.await_args_list)
    assert "r.scope='exhibition'" in sql and "r.status='pending'" in sql
    assert "insert into inkfig_internal.exhibition_media_deletions" in sql
    for table in ("work_video_frame_embeddings", "work_embeddings", "work_tags"):
        assert f"delete from public.{table}" in sql
    db.commit.assert_not_awaited()
    storage.delete_rejected_exhibition.assert_not_awaited()
    assert await private_submission_media(storage, [dict(row, media_removed=True)]) == {}
    storage.private_photos.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("video", [False, True])
async def test_only_scoped_private_objects_are_deleted(video: bool) -> None:
    storage = object.__new__(R2ImageStorage)
    objects = MagicMock()
    storage.objects = objects
    path = ("r2-video/" if video else "") + f"{uuid4()}/{uuid4()}" + (".mp4" if video else ".jpg")
    key = ("exhibition-originals/" if video else "private/images/") + path
    image = key + ".poster.jpg" if video else key
    sizes = [image + f".feed-{n}.webp" for n in (320, 640)]
    objects.client.list_objects_v2.return_value = {"Contents": [{"Key": s} for s in sizes + [image + ".feed-other.webp"]]}
    await storage.delete_rejected_exhibition(path)
    staging = ([prefix + path + suffix for prefix in ("uploads/", "content-review/")
                for suffix in ("", ".poster.jpg")] if video else ["uploads/images/" + path])
    assert {c.args for c in objects.delete.call_args_list} == {(PRIVATE, s) for s in [key, image, *sizes, *staging]}


@pytest.mark.asyncio
async def test_storage_failure_remains_retryable_until_success() -> None:
    storage = MagicMock(spec=R2ImageStorage)
    db = AsyncMock(spec=AsyncSession)
    result = MagicMock()
    db.execute.return_value = result
    owner, work = uuid4(), uuid4()
    result.mappings.return_value.all.return_value = [
        dict(owner_user_id=owner, work_id=work, storage_bucket=R2_STAGING_BUCKET,
             storage_path=f"r2-video/{owner}/{work}.webm")]
    storage.delete_rejected_exhibition.side_effect = [OSError(), None]
    await rejected_media.cleanup(db, storage, work)
    assert db.execute.await_count == 1
    await rejected_media.cleanup(db, storage)
    assert "set media_deleted_at" in str(db.execute.await_args_list[-1].args[0])
    assert storage.delete_rejected_exhibition.await_count == 2


def test_rejection_requires_a_strict_choice_even_when_deleting() -> None:
    for delete in (False, True):
        base = dict(status="rejected", reason="Policy", delete_media=delete)
        for invalid in ({}, {"allow_resubmission": None}, {"allow_resubmission": "yes"}, {"allow_resubmission": 0}):
            with pytest.raises(ValueError):
                ReviewInput.model_validate({**base, **invalid})
        for choice in (True, False):
            data = ReviewInput.model_validate({**base, "allow_resubmission": choice})
            assert data.allow_resubmission is choice
    with pytest.raises(ValueError):
        ReviewInput(status="approved", allow_resubmission=True)
