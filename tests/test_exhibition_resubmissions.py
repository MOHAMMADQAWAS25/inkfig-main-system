import asyncio
import os
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import event as sql_event, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.app.services.work_service import WorkService
from src.entities.dto.exhibitions import ExhibitionError
from src.entities.dto.works import CreateWorkUploadRequest, UpdateWorkRequest
from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.infrastructure.integrations.r2_objects import PRIVATE
from src.infrastructure.repositories.exhibition_repository import SqlAlchemyExhibitionRepository


def test_replacement_requires_exhibition() -> None:
    with pytest.raises(ValidationError, match="requires an exhibition"):
        CreateWorkUploadRequest(title="Revision", type_id=uuid4(), resubmitted_from_id=uuid4(),
                                file_name="file.png", file_size=80, mime_type="image/png")


def test_identical_replacement_rejected_before_analysis() -> None:
    service = object.__new__(WorkService)
    store = Mock(read_private_source=AsyncMock(return_value=b"same"))
    setattr(service, "_storage", store)
    with pytest.raises(ExhibitionError, match="Change the artwork"):
        asyncio.run(service._check_replacement("original", b"same"))
    asyncio.run(service._check_replacement("original", b"different"))
    asyncio.run(service._check_replacement(None, b"same"))
    assert store.read_private_source.await_count == 2


@pytest.mark.parametrize("video", [True, False])
def test_clone_copies_only_private_media(video: bool) -> None:
    storage = object.__new__(R2ImageStorage)
    objects = Mock()
    setattr(storage, "objects", objects)
    path = "r2-video/old.mp4" if video else "old.jpg"
    original = ("exhibition-originals/" if video else "private/images/") + path
    poster = original + ".poster.jpg" if video else original
    objects.client.list_objects_v2.return_value = {"Contents": [
        {"Key": poster + ".feed-320.webp"}, {"Key": "other.jpg"}]}
    copied = asyncio.run(storage.clone_exhibition(path, path.replace("old", "new")))
    assert len(copied) == (3 if video else 2)
    for call in objects.client.copy_object.call_args_list:
        assert call.kwargs["Bucket"] == call.kwargs["CopySource"]["Bucket"] == PRIVATE
        assert call.kwargs["CopySource"]["Key"].startswith(original)
        assert call.kwargs["Key"].startswith(original.replace("old", "new"))


@pytest.mark.skipif(not os.getenv("WATERMARK_TEST_DB"), reason="isolated PostgreSQL required")
def test_revision_transaction() -> None:
    asyncio.run(_exercise())


async def _exercise() -> None:
    url = os.environ["WATERMARK_TEST_DB"]
    assert "@127.0.0.1:" in url and url.endswith("/watermark_test")
    schema = "revisions_" + uuid4().hex
    engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
    # Keep the private ledger isolated in the same per-test schema as the works.
    @sql_event.listens_for(engine.sync_engine, "before_cursor_execute", retval=True)
    def scope_ledger(conn: object, cursor: object, statement: str, parameters: object,
                     context: object, executemany: bool) -> tuple[str, object]:
        return statement.replace("inkfig_internal.", "").replace("public.user_accounts", "user_accounts"), parameters

    ddl = """
        create function block_until(uuid,text,uuid default null) returns timestamptz language sql as 'select null::timestamptz';
        create table restriction_history(user_id uuid,actor_id uuid,exhibition_id uuid,scope text,previous_level text,
          new_level text,reason text,duration_hours int,current_block boolean default true,expires_at timestamptz);
        create table user_roles(user_id uuid,role_code text);
        create table exhibition_media_deletions(work_id uuid primary key);
        create table user_accounts(user_id uuid primary key, is_active boolean default true,
          email text default '12345678@students.hebron.edu', email_verified_at timestamptz default now(),
          account_status text default 'active', participation_blocked boolean default false);
        create function participation_fingerprint(uuid,text,timestamptz) returns text language sql as 'select $2';
        create table exhibition_participation_verifications(user_id uuid, exhibition_id uuid, email_fingerprint text);
        create table exhibitions(exhibition_id uuid primary key, allowed_colleges text[], participation_opens_at timestamptz default now()-interval '1 hour',
          participation_closes_at timestamptz default now()+interval '1 hour', event_at timestamptz default now()+interval '2 hours');
        create table exhibition_blocks(exhibition_id uuid, user_id uuid, blocked_by uuid, reason text,
          created_at timestamptz default now(), level text default 'full', primary key(exhibition_id,user_id));
        create table user_profiles(user_id uuid, full_name text, college text);
        create table works(work_id uuid primary key, owner_user_id uuid, upload_exhibition_id uuid, status text, title text,
          description text default '', type_id uuid, secondary_type_id uuid, storage_bucket text default 'works-review',
          storage_path text unique, media jsonb, mime_type text, file_size bigint, video_duration_ms integer,
          tags_reviewed boolean,tags_scored_at timestamptz,published_at timestamptz);
        create table exhibition_submissions(submission_id uuid primary key default gen_random_uuid(), work_id uuid unique,
          user_id uuid, exhibition_id uuid, status text default 'pending', reviewer_user_id uuid, reviewed_at timestamptz,
          created_at timestamptz default now(), rejection_reason text);
        create table work_types(type_id uuid,code text,is_active boolean);
        create table work_links(work_id uuid, position integer, url text, label text);
        create table work_embeddings(work_id uuid,embedding text,model_name text);
        create table work_video_frame_embeddings(work_id uuid,timestamp_ms int,model_name text,embedding text);
        create table work_tags(work_id uuid,tag_key text,position int,similarity_score real,tag_share real);
        create table work_content_reviews(work_id uuid, owner_user_id uuid, title text, scope text, flagged_captions jsonb, video_timestamp_ms integer);
    """
    ddl += Path("migrations/20261214_046_exhibition_resubmissions.sql").read_text().replace("public.", "")
    ddl += Path("migrations/20261217_059_exhibition_resubmission_choice.sql").read_text().replace("public.", "")
    owner, event, source, work, category = [uuid4() for _ in range(5)]
    params = dict(owner=owner, event=event, source=source, work=work, category=category)
    storage = Mock(spec=R2ImageStorage)
    storage.clone_exhibition = AsyncMock(return_value=["private/images/new"])
    try:
        async with engine.begin() as conn:
            await conn.execute(text(f"create schema {schema}"))
            for statement in ddl.split(";"):
                if statement.strip():
                    await conn.execute(text(statement))
            for query in [
                "insert into user_accounts(user_id) values(:owner)",
                "insert into exhibitions(exhibition_id) values(:event)",
                "insert into exhibition_participation_verifications select user_id,:event,email from user_accounts",
                "insert into work_types values(:category,'photo',true)",
                "insert into works(work_id,owner_user_id,upload_exhibition_id,status,title,type_id,storage_path) values(:work,:owner,:event,'published','Art',:category,'old.jpg')",
                "insert into exhibition_submissions(submission_id,work_id,user_id,exhibition_id,status,rejection_reason,allow_resubmission) values(:source,:work,:owner,:event,'rejected','Change title',true)",
                "insert into work_content_reviews values(:work,:owner,'Art','exhibition','{}',null)",
                "insert into work_embeddings values(:work,'vector','model')",
                "insert into work_tags values(:work,'flower',0,0.8,1)"
            ]:
                await conn.execute(text(query),params)
        async with AsyncSession(engine) as session:
            repo = SqlAlchemyExhibitionRepository(session, storage, storage)
            data = UpdateWorkRequest(title="New title", type_id=category)
            with patch.object(repo, "allowed", AsyncMock(return_value=True)), patch(
                "src.infrastructure.repositories.resubmissions.publish_exhibition_updates", AsyncMock()
            ):
                reviewer = uuid4()
                await session.execute(text("insert into user_roles values(:user,'user'),(:actor,'supervisor')"),{"user":owner,"actor":reviewer})
                with patch("src.infrastructure.repositories.exhibition_repository.publish_exhibition_updates", AsyncMock()), patch("src.infrastructure.repositories.exhibition_repository.notify_media_change") as notify:
                    await repo.block(event, owner, reviewer, "Initial reason")
                    await repo.block(event, owner, reviewer, "Stale menu")
                    notify.assert_not_awaited()
                    saved = (await session.execute(text("select blocked_by,reason from exhibition_blocks"))).one()
                    assert tuple(saved) == (reviewer, "Initial reason")
                    await repo.block(event, owner, reviewer, None)
                    assert await session.scalar(text("select count(*) from exhibition_blocks")) == 0
                for user, exhibit in [(uuid4(),event),(owner,uuid4())]:
                    with pytest.raises(ExhibitionError, match="not found"):
                        await repo.require_rejected(exhibit,user,source)
                with pytest.raises(ExhibitionError, match="Change the artwork"):
                    await repo.resubmit(event,source,owner,UpdateWorkRequest(title=" Art ",type_id=category))
                await session.rollback()
                for query, reason in [
                    ("update exhibition_submissions set allow_resubmission=false", "Resubmission is not allowed"),
                    ("insert into exhibition_media_deletions values(:work)", "Replace the file"),
                    ("insert into exhibition_blocks values(:event,:owner)", "blocked"),
                    ("update exhibitions set event_at=now()", "not open"),
                    ("update exhibition_submissions set status='approved'", "latest rejected"),
                    ("update exhibition_submissions set status='pending'", "latest rejected"),
                ]:
                    await session.execute(text(query),params)
                    with pytest.raises(ExhibitionError,match=reason):
                        await repo.resubmit(event,source,owner,data)
                    await session.rollback()
                storage.clone_exhibition.assert_not_called()
                # Ten pending works must not prevent either a new upload or an allowed revision.
                await session.execute(text("""
                    insert into exhibition_submissions(exhibition_id,user_id,work_id)
                    select :event,:owner,gen_random_uuid() from generate_series(1,10)
                """), params)
                await session.commit()
                await repo.validate_upload(event, owner)
                await session.rollback()
                # Two browsers click submit at the same time against the same parent.
                async def submit() -> str:
                    async with AsyncSession(engine) as other:
                        candidate = SqlAlchemyExhibitionRepository(other, storage, storage)
                        with patch.object(candidate, "allowed", AsyncMock(return_value=True)):
                            try:
                                return str(await candidate.resubmit(event,source,owner,data))
                            except ExhibitionError as error:
                                assert error.status == 409
                                return "conflict"
                outcomes = await asyncio.gather(submit(), submit())
                assert outcomes.count("conflict") == 1
                assert await session.scalar(text("""
                    select count(*) from exhibition_submissions
                    where exhibition_id=:event and user_id=:owner and status='pending'
                """), params) == 11
                child = UUID(next(item for item in outcomes if item != "conflict"))
                storage.clone_exhibition.assert_awaited_once()
                with pytest.raises(ExhibitionError,match="latest rejected"):
                    await repo.resubmit(event,source,owner,data)
                await session.rollback()
                history = await repo.attempts(event,child,owner)
                assert [(r.attempt_number,r.status) for r in history] == [(1,"rejected"),(2,"pending")]
                assert history[0].rejection_reason == "Change title"
                assert history[0].next_submission_id == child and history[1].resubmitted_from_id == source
                with pytest.raises(ExhibitionError,match="not found"):
                    await repo.attempts(event,child,uuid4())
                for table in ["work_tags","work_embeddings","work_content_reviews"]:
                    assert await session.scalar(text(f"select count(*) from {table}")) == 2
                await session.execute(text("update exhibition_submissions set status='rejected',allow_resubmission=true where submission_id=:id"),{"id":child})
                third = await repo.resubmit(event,child,owner,UpdateWorkRequest(title="Third",type_id=category))
                assert (await repo.attempts(event,source,None))[-1].submission_id == third
                await session.execute(text("delete from exhibition_submissions where submission_id=:id"),{"id":third})
                await repo.require_rejected(event,owner,child)
                draft = uuid4()
                await session.execute(text("""
                    insert into works(work_id,owner_user_id,upload_exhibition_id,status,resubmission_source_id)
                    values(:draft,:owner,:event,'draft',:child)
                """), {**params,"draft":draft,"child":child})
                await session.execute(text("insert into exhibition_blocks values(:event,:owner)"),params)
                with pytest.raises(ExhibitionError,match="blocked"):
                    await repo.stage_upload_submission(event,owner,draft)
                await session.execute(text("delete from exhibition_blocks where user_id=:owner"),params)
                renewed = await repo.stage_upload_submission(event,owner,draft)
                last = (await repo.attempts(event,renewed,None))[-1]
                assert last.attempt_number == 3 and last.media_replaced
    finally:
        async with engine.begin() as conn:
            await conn.execute(text(f"drop schema if exists {schema} cascade"))
        await engine.dispose()


def test_public_gallery_does_not_reveal_attempt_metadata() -> None:
    from datetime import UTC, datetime
    session = Mock()
    result = Mock()
    result.mappings.return_value.all.return_value = [dict(
        submission_id=uuid4(),work_id=uuid4(),user_id=uuid4(),status="approved",title="Revised",
        rejection_reason=None,created_at=datetime.now(UTC),artist_name="Artist",storage_path="key",
        upload_exhibition_id=uuid4(),allow_resubmission=False,attempt_number=3,resubmitted_from_id=uuid4(),
    )]
    session.execute = AsyncMock(return_value=result)
    storage = Mock()
    storage.profile_avatar_url.return_value = None
    repo = SqlAlchemyExhibitionRepository(session, storage, storage)
    with patch("src.infrastructure.repositories.exhibition_repository.delivery_media",
               return_value={"image_url":"watermarked","video_url":None}):
        page = asyncio.run(repo.submissions(uuid4(),None,"public",20,0))
    assert not {"allow_resubmission","attempt_number","resubmitted_from_id","next_submission_id"} & page[0].model_dump().keys()
