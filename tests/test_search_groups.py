"""Run against an isolated, migrated PostgreSQL via INKFIG_SEARCH_GROUP_TEST."""
import os
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.app.services.suggestions import Suggestions
from src.infrastructure.repositories.suggestions import SqlSuggestions, candidate_query


@pytest.mark.asyncio
@pytest.mark.skipif(os.getenv("INKFIG_SEARCH_GROUP_TEST") != "1", reason="opt-in isolated PostgreSQL")
async def test_grouping_and_retirement() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    assert engine.url.host == "127.0.0.1"
    try:
        async with AsyncSession(engine) as db:
            async def group(value: str) -> str:
                return str(await db.scalar(text("select inkfig_internal.search_group(:v)"), {"v":value}))

            assert await group("Moon with a black cat") == await group("Black cat and the moon")
            assert await group("القَمَر مع القطة السوداء") == await group("قطة سوداء مع قمر")
            assert await group("قمر فوق جبل") != await group("قمر تحت جبل")
            for other in ["white cat over mountain", "black cat under mountain", "black cat without mountain"]:
                assert await group("a black cat over the mountain") != await group(other)
            assert await group("cat chasing dog") != await group("dog chasing cat")
            users = [uuid4() for _ in range(3)]
            for actor in users:
                await db.execute(text("""
                    insert into user_accounts(user_id,email,password_hash,is_active,email_verified_at,created_at)
                    values(:id,:email,'disabled',true,now(),now()-interval '30 days')
                """), {"id":actor,"email":f"test-{actor.hex}@hebron.edu"})
            work = uuid4()
            await db.execute(text("""
                insert into works(work_id,owner_user_id,type_id,title,storage_path,mime_type,file_size,status)
                select :id,:actor,type_id,'Group test',:path,'image/jpeg',100,'published'
                from work_types where is_active limit 1
            """), {"actor":users[0],"id":work,"path":f"{work}.jpg"})
            await db.execute(text("""
                insert into work_embeddings(work_id,embedding,model_name)
                values (:id,cast(:vector as extensions.vector),'group-test')
            """), {"id":work,"vector":str([1]+[0]*1023)})
            mock = AsyncMock()
            service = Suggestions(mock, "local-only")
            phrase = "Moon with a black cat"

            async def record(actor: UUID, value: str, matched: bool) -> None:
                mock.reset_mock()
                await service.record(value,uuid4(),matched,actor,[work] if matched else [])
                mock.record.assert_awaited_once()
                await SqlSuggestions.record_in(db,mock.record.await_args.args[0])

            async def lookup(prefix: str) -> list[str]:
                sql, args = candidate_query(prefix, None, None, None, False)
                return [row.phrase for row in await db.execute(text(sql),args)]

            await db.execute(text("""
                insert into tags(key,name_en,name_ar,category)
                values('audit_cat','Cat','قطة','subject') on conflict do nothing
            """))
            # A brand-new verified account can share ordinary words and typos as entered.
            await db.execute(text("update user_accounts set created_at=now() where user_id=:id"), {"id":users[1]})
            for value in ("trees on the mountions", "very very little cats", "غيمة وردية صغيرة"):
                await record(users[1], value, True)
                assert value in await lookup(value[:4])
            await record(users[1], "empty forest", False)
            assert not await lookup("empty forest")
            await db.execute(text("update user_accounts set email_verified_at=null where user_id=:id"), {"id":users[1]})
            await record(users[1], "private scene", True)
            assert not await lookup("private scene")
            await db.execute(text("update user_accounts set email_verified_at=now() where user_id=:id"), {"id":users[1]})
            await db.execute(text("update inkfig_internal.search_policy set daily_limit=3"))
            await record(users[1], "over quota", True)
            assert not await lookup("over quota")
            await db.execute(text("update inkfig_internal.search_policy set daily_limit=10"))
            await record(users[0],"Cat",True)
            assert "Cat" in await lookup("ca")
            await record(users[0],phrase,True)
            await record(users[0],"Black cat and moon",True)
            assert await db.scalar(text("""
                select sum(search_count) from inkfig_internal.search_suggestions
                where group_key=inkfig_internal.search_group(:v) and work_id is null
            """),{"v":phrase}) == 1
            for _ in range(3):
                await record(users[0],phrase,False)
            await record(users[1],phrase,False)
            assert phrase in await lookup("moon")
            await record(users[2],phrase,False)
            assert phrase not in await lookup("moon")
            await record(users[0],phrase,True)
            assert phrase in await lookup("moon")
            await db.execute(text("update works set status='draft' where work_id=:id"),{"id":work})
            assert phrase not in await lookup("moon")
            assert "Cat" not in await lookup("ca")
            await db.rollback()
    finally:
        await engine.dispose()
