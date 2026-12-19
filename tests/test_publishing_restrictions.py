from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.exhibition_service import ExhibitionService
from src.entities.dto.exhibitions import ExhibitionError
from src.entities.repositories.exhibitions import ExhibitionRepository
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository


@pytest.mark.asyncio
@pytest.mark.parametrize("video", [False, True])
async def test_block_before_draft_and_during_publication(video: bool) -> None:
    session = AsyncMock(spec=AsyncSession)
    repo = SqlAlchemyWorkRepository(session, Mock())
    owner, work = uuid4(), uuid4()
    session.scalar.return_value = False
    with pytest.raises(ExhibitionError, match="Public publishing") as denied:
        await repo.create_draft(work, owner, Mock(exhibition_id=None), "bucket", "path")
    assert denied.value.status == 403
    session.add.assert_not_called()
    draft = SimpleNamespace(status="draft", upload_exhibition_id=None, mime_type="video/mp4" if video else "image/jpeg")
    session.scalar.side_effect = [draft, False]
    with pytest.raises(ExhibitionError, match="Public publishing"):
        if video:
            await repo.publish_video(work, owner, Mock(), [], "test", uuid4(), 1000)
        else:
            await repo.finish_screened_photo(work, owner, uuid4(), None, "bucket", [], "test", {})
    assert draft.status == "draft"
    session.scalar.side_effect = [draft]
    assert await repo._lock_upload(work, owner, rejecting=True) is draft
    draft.upload_exhibition_id = uuid4()
    session.scalar.side_effect = [draft]
    assert await repo._lock_upload(work, owner) is draft


@pytest.mark.asyncio
async def test_college_restriction_stops_reuse_and_new_entries_before_work_changes() -> None:
    session = AsyncMock(spec=AsyncSession)
    repo = SqlAlchemyWorkRepository(session, Mock())._exhibitions
    event, owner, source = uuid4(), uuid4(), uuid4()
    for reuse in (False, True):
        session.scalar.side_effect = [True, event, "college_mismatch"]
        with pytest.raises(ExhibitionError, match="college") as denied:
            if reuse:
                await repo.resubmit(event, source, owner, Mock())
            else:
                await repo.stage_upload_submission(event, owner, uuid4())
        assert denied.value.status == 403
    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_all_exhibitions_block_stops_reuse_and_new_entries() -> None:
    session = AsyncMock(spec=AsyncSession)
    repo = SqlAlchemyWorkRepository(session, Mock())._exhibitions
    event, owner, source = uuid4(), uuid4(), uuid4()
    for reuse in (False, True):
        session.scalar.side_effect = [True, event, "blocked"]
        with pytest.raises(ExhibitionError, match="all exhibitions") as denied:
            if reuse:
                await repo.resubmit(event, source, owner, Mock())
            else:
                await repo.stage_upload_submission(event, owner, uuid4())
        assert denied.value.status == 403
    session.execute.assert_not_awaited()
    session.scalar.side_effect = [True, event, "allowed", True, True]
    with pytest.raises(ExhibitionError, match="this exhibition"):
        await repo.validate_upload(event, owner)
    session.scalar.side_effect = [True, event, "allowed", True, False, False]
    with pytest.raises(ExhibitionError, match="Verify your university email"):
        await repo.validate_upload(event, owner)
    session.scalar.side_effect = [True, event, "allowed", True, False, True]
    await repo.validate_upload(event, owner)


@pytest.mark.asyncio
async def test_cross_exhibition_controls_require_status_grant_and_are_paginated() -> None:
    repo = AsyncMock(spec=ExhibitionRepository)
    service = ExhibitionService(repo, Mock(), Mock())
    actor, target = uuid4(), uuid4()
    repo.allowed.side_effect = lambda user, code: code == "exhibitions.manage"
    with pytest.raises(ExhibitionError):
        await service.participation_blocks(actor, target, 2, 5)
    repo.participation_blocks.assert_not_called()
    repo.allowed.side_effect = None
    repo.allowed.return_value = True
    repo.participation_blocks.return_value = [{"name": key} for key in ("a", "b", "c")]
    page = await service.participation_blocks(actor, target, 2, 5)
    repo.participation_blocks.assert_awaited_once_with(actor, target, 3, 5)
    assert page == {"items": [{"name": "a"}, {"name": "b"}], "next_cursor": 7}


@pytest.mark.asyncio
async def test_non_students_cannot_submit_or_reuse_a_rejected_work() -> None:
    session = AsyncMock(spec=AsyncSession)
    repo = SqlAlchemyWorkRepository(session, Mock())._exhibitions
    event, owner, source = uuid4(), uuid4(), uuid4()
    for reuse in (False, True):
        session.scalar.side_effect = [True, event, "not_student"]
        with pytest.raises(ExhibitionError, match="Only student") as denied:
            if reuse:
                await repo.resubmit(event, source, owner, Mock())
            else:
                await repo.stage_upload_submission(event, owner, uuid4())
        assert denied.value.status == 403
        query = str(session.scalar.call_args.args[0])
        assert "students[.]hebron[.]edu" in query and "email_verified_at IS NOT NULL" in query
    session.execute.assert_not_awaited()
