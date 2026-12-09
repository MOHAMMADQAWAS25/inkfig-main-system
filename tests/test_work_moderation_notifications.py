from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.works import ModeratedWorkTarget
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
