from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.work_service import WorkService
from src.entities.dto.works import ModerateWorkDeletionRequest, ModeratedWorkTarget
from src.entities.exceptions.works import StorageDeleteError
from src.interface.api.routes import works
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories import work_repository


@pytest.mark.asyncio
@pytest.mark.parametrize("deleted", [True, False])
async def test_moderation_notifies_only_after_successful_deletion(
    monkeypatch: pytest.MonkeyPatch, deleted: bool,
) -> None:
    target = ModeratedWorkTarget(
        work_id=uuid4(), owner_user_id=uuid4(), type_id=uuid4(),
        title="Forest study", description="", storage_bucket="works",
        storage_path="forest.jpg", mime_type="image/jpeg",
    )
    moderator = uuid4()
    session = MagicMock(spec=AsyncSession)
    session.scalar = AsyncMock(return_value=target.work_id if deleted else None)
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    repository = work_repository.SqlAlchemyWorkRepository(
        cast(AsyncSession, session), cast(SupabaseWorkStorage, AsyncMock()),
    )

    async def publish(_: AsyncSession, recipient: object) -> None:
        assert recipient == target.owner_user_id
        session.commit.assert_awaited_once()

    live = AsyncMock(side_effect=publish)
    monkeypatch.setattr(work_repository, "publish_notifications_changed", live)
    reason = "Copyright violation confirmed."
    assert await repository.delete_moderated(target, moderator, reason) is deleted
    if not deleted:
        session.execute.assert_not_awaited()
        session.rollback.assert_awaited_once()
        live.assert_not_awaited()
        return

    sql, params = session.execute.await_args.args
    assert "work_deleted" in str(sql)
    assert params == {
        "owner": target.owner_user_id, "moderator": moderator,
        "title": target.title, "reason": reason,
        "key": f"work_deleted:{target.work_id}",
    }
    live.assert_awaited_once_with(session, target.owner_user_id)


@pytest.mark.asyncio
async def test_report_deletion_does_not_commit_status_on_storage_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    session = AsyncMock(spec=AsyncSession)
    work_id, moderator_id, report_id = uuid4(), uuid4(), uuid4()
    session.scalar.return_value = work_id
    service = AsyncMock(spec=WorkService)
    service.delete_as_moderator.side_effect = StorageDeleteError
    publish = AsyncMock()
    monkeypatch.setattr(works, "publish_reports_changed", publish)
    request = ModerateWorkDeletionRequest(reason="Copyright violation")
    with pytest.raises(HTTPException) as error:
        await works.delete_reported_work(report_id, request, service, session, moderator_id, moderator_id)
    assert error.value.status_code == 503
    service.delete_as_moderator.assert_awaited_once_with(work_id, moderator_id, request)
    session.commit.assert_not_awaited()
    publish.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("valid", [True, False])
async def test_exhibition_report_removal_uses_existing_workflow(
    monkeypatch: pytest.MonkeyPatch, valid: bool
) -> None:
    session = AsyncMock(spec=AsyncSession)
    work_id, actor, report_id, exhibition_id = uuid4(), uuid4(), uuid4(), uuid4()
    session.scalar.side_effect = [work_id, work_id if valid else None]
    service = AsyncMock(spec=works.ExhibitionService)
    publish = AsyncMock()
    monkeypatch.setattr(works, "publish_reports_changed", publish)
    request = ModerateWorkDeletionRequest(reason="Copyright violation")
    operation = works.remove_reported_exhibition_work(
        report_id, exhibition_id, request, service, session, actor, actor
    )
    if valid:
        await operation
        service.remove_work.assert_awaited_once_with(actor, exhibition_id, work_id, request.reason)
        publish.assert_awaited_once()
    else:
        with pytest.raises(HTTPException) as error:
            await operation
        assert error.value.status_code == 409
        service.remove_work.assert_not_awaited()
        publish.assert_not_awaited()
    session.commit.assert_not_awaited()
