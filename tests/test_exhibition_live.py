from datetime import UTC, datetime
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.exhibition_service import ExhibitionService
from src.entities.dto.exhibitions import ExhibitionError
from src.entities.repositories.exhibitions import ExhibitionRepository
from src.entities.repositories.works import WorkMediaProcessor, WorkStorage
from src.infrastructure.integrations.notification_realtime import (
    publish_exhibition_updates,
)
from src.infrastructure.repositories.exhibition_repository import (
    SqlAlchemyExhibitionRepository,
)


def fixture(status: str = "pending") -> tuple[SqlAlchemyExhibitionRepository, AsyncMock, object]:
    session = AsyncMock(spec=AsyncSession)
    result = MagicMock()
    owner = uuid4()
    result.mappings.return_value.first.return_value = {"user_id": owner, "status": status, "rejection_reason": None, "withdrawal_status": None, "withdrawal_requested_at": datetime.now(UTC)}
    session.execute.return_value = result
    session.scalar.side_effect = lambda statement, *_: False if "full_exhibition_blocks" in str(statement) else datetime.now(UTC)
    repo = SqlAlchemyExhibitionRepository(cast(AsyncSession, session), MagicMock(), MagicMock())
    return repo, session, owner


@pytest.mark.asyncio
async def test_pending_counter_requires_manager_permission() -> None:
    repository = AsyncMock()
    service = ExhibitionService(cast(ExhibitionRepository, repository), cast(WorkStorage, AsyncMock()), cast(WorkMediaProcessor, AsyncMock()))
    with pytest.raises(ExhibitionError):
        await service.pending_counts(None)
    repository.allowed.return_value = False
    with pytest.raises(ExhibitionError):
        await service.pending_counts(uuid4())
    repository.pending_counts.assert_not_awaited()
    repository.allowed.return_value = True
    repository.pending_counts.return_value = {"items": [], "total": 0}
    assert await service.pending_counts(uuid4()) == {"items": [], "total": 0}


@pytest.mark.asyncio
async def test_decision_notification_is_inserted_before_commit_and_delivery_after() -> None:
    repo, session, _owner = fixture()
    events: list[str] = []
    async def inserted(*args: object) -> None:
        events.append("notification")
    async def committed() -> None:
        events.append("commit")
    async def published(*args: object, **kwargs: object) -> None:
        events.append("websocket")
    session.commit.side_effect = committed
    with patch.object(repo, "decision_notification", side_effect=inserted) as notification, patch("src.infrastructure.repositories.exhibition_repository.publish_exhibition_updates", side_effect=published):
        await repo.review(uuid4(), uuid4(), uuid4(), "rejected", "Wrong theme", allow_resubmission=False)
    assert events == ["notification", "commit", "websocket"]
    assert notification.call_args.args[3] == "submission_rejected"
    assert notification.call_args.args[4] == "Wrong theme"


@pytest.mark.asyncio
async def test_deletion_only_runs_after_rejection_commits() -> None:
    repo, session, _ = fixture()
    work = uuid4()
    session.execute.return_value.mappings.return_value.first.return_value["work_id"] = work
    with (patch("src.infrastructure.repositories.rejected_media.enqueue") as enqueue,
          patch("src.infrastructure.repositories.rejected_media.cleanup") as cleanup,
          patch.object(repo, "decision_notification"), patch("src.infrastructure.repositories.exhibition_repository.publish_exhibition_updates")):
        session.commit.side_effect = RuntimeError
        with pytest.raises(RuntimeError):
            await repo.review(uuid4(), uuid4(), uuid4(), "rejected", "Reason", delete_media=True, allow_resubmission=True)
        enqueue.assert_awaited_once()
        cleanup.assert_not_awaited()
        session.commit.side_effect = None
        await repo.review(uuid4(), uuid4(), uuid4(), "rejected", "Reason", delete_media=True, allow_resubmission=True)
        cleanup.assert_awaited_once_with(session, repo.works, work)


@pytest.mark.asyncio
async def test_direct_removal_requires_its_own_permission() -> None:
    repository = AsyncMock(spec=ExhibitionRepository)
    service = ExhibitionService(repository, MagicMock(), MagicMock())
    actor, event, work = uuid4(), uuid4(), uuid4()
    repository.allowed.return_value = False
    with pytest.raises(ExhibitionError):
        await service.remove_work(actor, event, work, "Violation")
    repository.allowed.assert_awaited_once_with(actor, "exhibitions.remove_work")
    repository.remove_work.assert_not_awaited()
    for scope in ("history", "withdrawals"):
        with pytest.raises(ExhibitionError):
            await service.submissions(actor, event, scope, 20, 0)
        repository.allowed.assert_awaited_with(actor, "exhibitions.manage")
    repository.allowed.return_value = True
    await service.remove_work(actor, event, work, "Violation")
    repository.remove_work.assert_awaited_once_with(event, work, actor, "Violation")


@pytest.mark.asyncio
async def test_repeated_approval_does_not_create_duplicate_notifications() -> None:
    repo, session, _ = fixture("approved")
    with patch.object(repo, "decision_notification", new_callable=AsyncMock) as notification:
        await repo.review(uuid4(), uuid4(), uuid4(), "approved", None)
    notification.assert_not_awaited()
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_notification_failure_prevents_decision_commit() -> None:
    repo, session, _ = fixture()
    with patch.object(repo, "decision_notification", side_effect=RuntimeError("write failure")), pytest.raises(RuntimeError):
        await repo.review(uuid4(), uuid4(), uuid4(), "rejected", "Wrong theme", allow_resubmission=False)
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["approved", "rejected"])
async def test_withdrawal_notifies_before_membership_removal(status: str) -> None:
    repo, session, _ = fixture("approved")
    with patch("src.infrastructure.repositories.exhibition_repository.publish_exhibition_updates", new_callable=AsyncMock) as publish:
        await repo.review_withdrawal(uuid4(), uuid4(), uuid4(), status, "Decision")
    statements = [str(call.args[0]) for call in session.execute.call_args_list]
    insert = next(i for i, sql in enumerate(statements) if "insert into notifications" in sql)
    audit = next(i for i, sql in enumerate(statements) if "insert into exhibition_withdrawal_audits" in sql)
    assert insert < audit
    assert "s.user_id<>:actor" in statements[insert]
    assert "on conflict do nothing" in statements[insert]
    publish.assert_awaited_once()
    session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_live_delivery_failure_cannot_fail_saved_decision() -> None:
    session = AsyncMock(spec=AsyncSession)
    with patch("src.infrastructure.integrations.notification_realtime.publish_exhibitions_changed", side_effect=RuntimeError("offline")), patch("src.infrastructure.integrations.notification_realtime.publish_notifications_changed", new_callable=AsyncMock) as notifications:
        await publish_exhibition_updates(session, uuid4(), uuid4(), notification=True)
    notifications.assert_awaited_once()


@pytest.mark.asyncio
async def test_count_totals_and_scope_match_visible_review_queue() -> None:
    repo, session, _ = fixture()
    session.execute.return_value.mappings.return_value.all.return_value = [{"exhibition_id": uuid4(), "submissions": 2, "withdrawals": 3}]
    counts = await repo.pending_counts()
    assert counts["total"] == 5
    sql = str(session.execute.call_args.args[0])
    assert "w.status='published'" in sql and "a.account_status='active'" in sql


@pytest.mark.asyncio
async def test_exhibition_signal_targets_only_verified_managers() -> None:
    from src.infrastructure.integrations.notification_realtime import (
        publish_exhibitions_changed,
    )
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = MagicMock()
    session.execute.return_value.scalars.return_value.all.return_value = []
    with patch("src.infrastructure.integrations.notification_realtime.get_settings", return_value=MagicMock(websocket_management_endpoint="https://example.test")):
        await publish_exhibitions_changed(session, uuid4())
    sql = str(session.execute.call_args.args[0])
    assert "p.permission_code=:permission" in sql
    assert session.execute.call_args.args[1] == {"permission": "exhibitions.manage"}
    assert "email_verified_at is not null" in sql and "c.user_id=cast(:user as uuid)" not in sql


@pytest.mark.asyncio
async def test_saved_decision_can_notify_without_refreshing_review_badge() -> None:
    session = AsyncMock(spec=AsyncSession)
    owner = uuid4()
    with patch("src.infrastructure.integrations.notification_realtime.publish_exhibitions_changed", new_callable=AsyncMock) as counts, patch("src.infrastructure.integrations.notification_realtime.publish_notifications_changed", new_callable=AsyncMock) as notifications:
        await publish_exhibition_updates(session, uuid4(), owner, notification=True, counts_changed=False)
    counts.assert_not_awaited()
    notifications.assert_awaited_once_with(session, owner)


@pytest.mark.asyncio
@pytest.mark.parametrize("allow", [True, False])
async def test_rejection_replay_cannot_change_retry_choice(allow: bool) -> None:
    repo, session, _ = fixture("rejected")
    row = session.execute.return_value.mappings.return_value.first.return_value
    row.update(allow_resubmission=allow, rejection_reason="Theme", superseded=False)
    event, source, actor = uuid4(), uuid4(), uuid4()
    await repo.review(event, source, actor, "rejected", "Theme", allow_resubmission=allow)
    with pytest.raises(ExhibitionError, match="already been reviewed"):
        await repo.review(event, source, actor, "rejected", "Theme", allow_resubmission=not allow)
    session.commit.assert_not_awaited()
    with patch.object(repo, "allowed", return_value=True):
        if allow:
            assert await repo.require_rejected(event, actor, source) == row
        else:
            with pytest.raises(ExhibitionError, match="Resubmission is not allowed"):
                await repo.require_rejected(event, actor, source)
