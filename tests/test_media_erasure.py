"""Exercise real lifecycle SQL with fake storage. Never run against a remote database."""
import os
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.infrastructure.repositories import media_erasure as clean


@pytest.mark.asyncio
@pytest.mark.skipif(os.getenv("INKFIG_EXHIBITION_DB_TEST")!="1", reason="local PostgreSQL only")
async def test_erasure_lifecycle() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    assert engine.url.host=="127.0.0.1"
    async with AsyncSession(engine) as db:
        owner, event, active = uuid4(), uuid4(), uuid4()
        await db.execute(text("""insert into user_accounts(user_id,email,password_hash,is_active,email_verified_at)
                    values(:owner,:mail,'!invalid!',true,now())"""),
                    {"owner":owner,"mail":f"{owner}@hebron.edu"})
        for key in (event, active):
            await db.execute(text("""insert into exhibitions(exhibition_id,creator_user_id,name,description,
                         participation_opens_at,participation_closes_at,event_at,event_ends_at)
                         values(:eid,:owner,'Example','Sample',now()-interval '4 days',now()-interval '3 days',
                                now()-interval '2 days', now()+interval '2 days')"""),{"owner":owner,"eid":key})

        async def make(state: str, legacy: bool=False) -> UUID:
            work=uuid4()
            await db.execute(text("""insert into works(work_id,owner_user_id,type_id,storage_bucket,title,
                storage_path,mime_type,file_size,status,upload_exhibition_id)
                values(:work,:owner,(select type_id from work_types where is_active limit 1),:bucket,
                        'Sample',:path,'image/jpeg',100,'published',:target)"""),
                {"work":work,"owner":owner,"path":f"{owner}/{work}.jpg",
                 "bucket":"works-review" if state else "works","target":event if state and not legacy else None})
            if state:
                await db.execute(text("""insert into exhibition_submissions(exhibition_id,user_id,work_id,status)
                         values(:eid,:owner,:work,:state)"""),dict(eid=event,owner=owner,work=work,state=state))
            return work

        approved, pending = await make("approved"),await make("pending")
        removed, rejected, withdrawn = await make("removed"),await make("rejected"),await make("withdrawn")
        shared = await make("removed",True)
        await db.execute(text("""insert into exhibition_submissions(exhibition_id,user_id,work_id,status)
                    values(:eid,:owner,:work,'approved')"""),dict(eid=active,owner=owner,work=shared))
        await db.execute(text("""insert into exhibition_blocks(exhibition_id,user_id,reason,blocked_by,level)
                    values(:eid,:owner,'Example',:owner,'full')"""),dict(eid=event,owner=owner))
        await db.execute(text("""update exhibition_submissions set withdrawal_status='pending',
             withdrawal_reason='Please remove',withdrawal_requested_at=now() where work_id=:work"""),{"work":approved})
        storage=MagicMock(spec=R2ImageStorage)
        storage.delete_rejected_exhibition=AsyncMock()
        storage.objects=MagicMock()
        storage.objects.purge=AsyncMock()
        storage._paths.return_value=["artworks/old.jpg"]
        storage.objects.exists.return_value=True
        with patch.object(clean,"_send") as sent:
            await clean.schedule(db)
            sent.assert_not_called()
            await db.execute(text("update exhibitions set event_ends_at=now()-interval '1 day' where exhibition_id=:id"),{"id":event})
            await clean.schedule(db)
            assert set(sent.call_args.args[0])=={f"erase:{k}" for k in (pending,removed,rejected,withdrawn)}
            await clean.schedule(db)
            sent.assert_called_once()
            storage.delete_rejected_exhibition.side_effect=[OSError(),None]
            with pytest.raises(OSError):
                await clean.erase(db,storage,removed)
            assert await db.scalar(text("select media_deleted_at is null from inkfig_internal.exhibition_media_deletions where work_id=:id"),{"id":removed})
            await db.execute(text("update inkfig_internal.exhibition_media_deletions set attempted_at=null where work_id=:id"),{"id":removed})
            await clean.erase(db,storage,removed)
            await clean.erase(db,storage,removed)
            assert storage.delete_rejected_exhibition.await_count==2
            # Purge on both the interrupted attempt and its successful retry, never after completion.
            assert storage.objects.purge.await_count == 2
            assert all(call.args[0] == ["artworks/old.jpg"] for call in storage.objects.purge.await_args_list)
            storage._paths.reset_mock()
            await db.execute(text("delete from exhibitions where exhibition_id=:id"),{"id":event})
            assert await db.scalar(text("select jsonb_array_length(history) from inkfig_internal.deleted_exhibitions where exhibition_id=:id"),{"id":event})
            assert await db.scalar(text("select cause from inkfig_internal.exhibition_media_deletions where work_id=:id"),{"id":approved})=="exhibition"
            assert not await db.scalar(text("select work_id from inkfig_internal.exhibition_media_deletions where work_id=:id"),{"id":shared})
            await clean.assets(db,storage,event)
            post=await make("")
            await clean.before_post_delete(db,storage,post)
            await db.execute(text("delete from works where work_id=:id"),{"id":post})
            await db.commit()
            storage.objects=MagicMock()
            storage.objects.purge=AsyncMock(side_effect=[OSError(),None])
            storage.delete_rejected_exhibition.side_effect=None
            storage._paths.return_value=["artworks/example.jpg","artworks/example.jpg.feed-200.webp"]
            await clean.after_post_delete(db,storage,post)
            await db.execute(text("update inkfig_internal.exhibition_media_deletions set attempted_at=null where work_id=:id"),{"id":post})
            await clean.erase(db,storage,post)
            storage._paths.assert_called_once()
            assert storage.objects.purge.await_count==2
            assert storage.objects.purge.await_args.args[0]==storage._paths.return_value
    await engine.dispose()
