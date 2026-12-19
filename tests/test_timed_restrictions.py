"""PostgreSQL regression test. Synthetic rows only, no external signals or media writes."""
import os
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.entities.dto.exhibitions import ExhibitionError
from src.infrastructure.repositories import exhibition_repository as module


class RollbackSession(AsyncSession):
    async def commit(self) -> None:
        await self.flush()


@pytest.mark.asyncio
@pytest.mark.skipif(os.environ.get("INKFIG_RESTRICTION_TEST") != "1", reason="Opt-in PostgreSQL rollback test")
async def test_restriction_expiry_and_frozen_results(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"], hide_parameters=True)
    monkeypatch.setattr(module, "publish_exhibition_updates", AsyncMock())
    monkeypatch.setattr(module, "private_submission_media", AsyncMock(return_value={}))
    monkeypatch.setattr(module, "delivery_media", Mock(return_value={"image_url": "/test", "video_url": None}))
    user, actor, voter, event, work, pending = (uuid4() for _ in range(6))
    params = dict(user=user, actor=actor, voter=voter, event=event, work=work)
    media = Mock()
    media.profile_avatar_url.return_value = None
    try:
        async with engine.connect() as connection:
            tx = await connection.begin()
            try:
                async with RollbackSession(bind=connection) as session:
                    repo = module.SqlAlchemyExhibitionRepository(session, media, media)
                    for person, role in [(actor, "supervisor"), (user, "user"), (voter, "user")]:
                        fixture = dict(id=person, role=role, email=f"exhibition-test-{person.hex}@hebron.edu",
                                       phone=str(person.int % 10**10).zfill(10))
                        await session.execute(text("""insert into user_accounts(user_id,email,password_hash,is_active,email_verified_at)
                            values(:id,:email,'disabled',true,now())"""), fixture)
                        await session.execute(text("""insert into user_profiles(user_id,email,full_name,phone_number,gender,date_of_birth,college)
                            values(:id,:email,'Synthetic user',:phone,'male','2000-01-01','information-technology')"""), fixture)
                        await session.execute(text("""insert into user_roles(user_id,role_code) values(:id,:role)
                            on conflict(user_id) do update set role_code=excluded.role_code"""), fixture)
                    await session.execute(text("""insert into exhibitions(exhibition_id,creator_user_id,name,description,
                        event_at,event_ends_at,participation_opens_at,participation_closes_at)
                        values(:event,:actor,'Synthetic show','Test',now()-interval '2 hours',now()+interval '2 hours',
                               now()-interval '2 days',now()-interval '1 day')"""), params)
                    for artwork, status in [(work, "approved"), (pending,"pending")]:
                        details = dict(**params, piece=artwork, path=f"{user}/{artwork}.jpg", status=status)
                        await session.execute(text("""insert into works(work_id,owner_user_id,type_id,title,storage_path,
                            mime_type,file_size,status,upload_exhibition_id)
                            select :piece,:user,type_id,'Test work',:path,'image/jpeg',100,'published',:event
                            from work_types where is_active limit 1"""), details)
                        await session.execute(text("""insert into exhibition_submissions(exhibition_id,user_id,work_id,status)
                            values(:event,:user,:piece,:status)"""), details)
                    await session.execute(text("""insert into exhibition_ratings(exhibition_id,work_id,user_id,score)
                        values(:event,:work,:voter,5)"""), params)
                    with pytest.raises(ExhibitionError):
                        await repo.block(event, actor, user, "Forbidden")
                    await repo.block(event, user, actor, "Participation only", "participation", 1)
                    assert (await repo.leaderboard(event, 10, 0))["total"] == 1
                    reviews = await repo.submissions(event, actor, "manage", 10, 0, "pending")
                    assert reviews[0].restrictions and reviews[0].restrictions[0].expires_at
                    assert (await repo.blocks(event, 10, 0))[0]["level"] == "participation"
                    old = await session.scalar(text("select id from inkfig_internal.restriction_history where user_id=:user and current_block"),params)
                    await repo.block(event, user, actor, "Full test", "full", 24)
                    await repo.block(event, user, actor, "Full test", "full", 24)
                    assert await session.scalar(text("select count(*) from notifications where recipient_user_id=:user"),params) == 2
                    assert not await session.scalar(text("select inkfig_internal.expire_restriction(:id)"),{"id":old})
                    assert (await repo.leaderboard(event,10,0))["total"] == 0
                    assert (await repo.review_counts(event))["pending"] == 0
                    assert not await repo.submissions(event,actor,"manage",10,0,"pending")
                    assert any(x.suspended for x in await repo.submissions(event,user,"current",10,0))
                    await session.execute(text("""update inkfig_internal.restriction_history set expires_at=now()-interval '1 second'
                        where user_id=:user and current_block"""),params)
                    assert (await repo.leaderboard(event,10,0))["total"] == 1
                    assert (await repo.review_counts(event))["pending"] == 1
                    await session.execute(text("""update user_accounts set participation_full=true,participation_blocked=true,
                        participation_updated_by=:actor,participation_updated_at=now() where user_id=:user"""),params)
                    await session.execute(text("""insert into inkfig_internal.restriction_history(user_id,actor_id,scope,
                        previous_level,new_level,reason) values(:user,:actor,'participation','none','full','Policy')"""),params)
                    assert await session.scalar(text("""select inkfig_internal.expire_restriction(id)
                        from inkfig_internal.restriction_history where user_id=:user and current_block and scope='single'"""),params)
                    assert (await repo.leaderboard(event,10,0))["total"] == 0
                    await session.execute(text("""update user_accounts set participation_full=false,participation_blocked=false
                        where user_id=:user"""),params)
                    await session.execute(text("update exhibitions set event_ends_at=now()-interval '1 minute' where exhibition_id=:event"),params)
                    await repo.block(event, user, actor, "After close")
                    board = (await repo.leaderboard(event,10,0))["items"]
                    assert len(board) == 1 and board[0]["unavailable"] and board[0]["rank"] == 1
                    assert not board[0]["image_url"] and not board[0]["artist_name"]
                    await repo.block(event, user, actor, None)
                    assert (await repo.leaderboard(event,10,0))["items"][0]["vote_count"] == 1
            finally:
                await tx.rollback()
    finally:
        await engine.dispose()
