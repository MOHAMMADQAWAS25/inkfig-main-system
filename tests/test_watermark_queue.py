import asyncio
import os
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.infrastructure.integrations import exhibition_media_worker as worker
from src.infrastructure.integrations import watermark_queue as queue


def test_sqs_delivery_targets_one_submission_and_propagates_failure(caplog: pytest.LogCaptureFixture) -> None:
    key = uuid4()
    event = {"Records": [{"eventSource": "aws:sqs", "body": str(key)}]}
    with patch.object(worker, "run_worker", side_effect=RuntimeError("retry")) as run:
        with pytest.raises(RuntimeError, match="retry"):
            worker.handler(event, None)
        run.assert_awaited_once_with(key)
        assert f"Watermark failed submission={key}" in caplog.text
        assert "error=RuntimeError" in caplog.text
    with patch.object(worker, "run_worker") as run:
        worker.handler({"source": "aws.events"}, None)
        run.assert_awaited_once_with()
        with pytest.raises(ValueError):
            worker.handler({"Records": [{"eventSource": "aws:sqs", "body": "invalid"}]}, None)


def test_batches_contain_ids_only_and_partial_failure_is_detected() -> None:
    keys = [uuid4() for _ in range(21)]
    with patch("boto3.client") as client:
        send = client.return_value.send_message_batch
        send.return_value = {"Failed": []}
        queue._send("queue", keys)
        batches = [call.kwargs["Entries"] for call in send.call_args_list]
        assert [len(batch) for batch in batches] == [10, 10, 1]
        assert [UUID(row["MessageBody"]) for batch in batches for row in batch] == keys
        send.return_value = {"Failed": [{"Id": "0"}]}
        with pytest.raises(RuntimeError, match="Incomplete"):
            queue._send("queue", keys[:1])


@pytest.mark.asyncio
async def test_committed_action_survives_queue_outage() -> None:
    key = uuid4()
    with patch.object(queue, "get_settings", return_value=Mock(watermark_queue_url="url")), \
            patch.object(queue, "send_jobs", side_effect=RuntimeError) as send:
        await queue.notify_media_change(submission=key)
        send.assert_awaited_once_with([key])


@pytest.mark.asyncio
@pytest.mark.skipif(not os.getenv("WATERMARK_TEST_DB"), reason="requires isolated local PostgreSQL")
async def test_concurrent_watermarks_and_recovery() -> None:
    url = os.environ["WATERMARK_TEST_DB"]
    engine = create_async_engine(url)
    assert engine.url.host == "127.0.0.1" and engine.url.database == "watermark_test"
    factory = async_sessionmaker(engine)
    first, second, exhibition = uuid4(), uuid4(), uuid4()
    storage = AsyncMock()
    started = asyncio.Barrier(2)

    async def render(*args: object) -> int:
        await asyncio.wait_for(started.wait(), timeout=6)
        return 12

    async with factory.begin() as db:
        for ddl in (
            "create table exhibitions(exhibition_id uuid primary key,logo_path text,name text)",
            "create table works(work_id uuid primary key,status text,storage_path text,mime_type text,owner_user_id uuid)",
            "create table user_accounts(user_id uuid,account_status text)",
            "create table exhibition_submissions(submission_id uuid primary key,exhibition_id uuid,work_id uuid,user_id uuid,status text)",
            "create table exhibition_blocks(exhibition_id uuid,user_id uuid)",
            "create table exhibition_media(submission_id uuid primary key,logo_path text,object_prefix text unique not null,ready bool default false,retry_at timestamptz default now(),render_version smallint default 1,exhibition_name text)",
            Path("migrations/20261214_045_watermark_cleanup.sql").read_text(),
        ):
            await db.execute(text(ddl))
        await db.execute(text("insert into exhibitions values (:id,'logo','Art')"), {"id": exhibition})
        for key in (first, second):
            params = {"id": key, "event": exhibition}
            await db.execute(text("insert into user_accounts values (:id,'active')"), params)
            await db.execute(text("insert into works values (:id,'published','path','image/jpeg',:id)"), params)
            await db.execute(text("insert into exhibition_submissions values (:id,:event,:id,:id,'approved')"), params)

    async def expire() -> None:
        async with factory.begin() as db:
            await db.execute(text("update exhibition_media set retry_at=now()"))

    async def current() -> tuple[str, str | None]:
        async with factory() as db:
            row = (await db.execute(text(
                "select object_prefix,cleanup_prefix from exhibition_media where submission_id=:id and ready"
            ), {"id": first})).one()
            return row[0], row[1]

    with patch.object(worker, "get_session_factory", return_value=factory), \
            patch.object(queue, "get_session_factory", return_value=factory), \
            patch.object(queue, "get_settings", return_value=Mock(watermark_queue_url="url")), \
            patch.object(worker, "send_jobs") as dispatch, patch.object(worker, "_render", side_effect=render) as draw:
        with patch.object(queue, "send_jobs") as enqueue:
            await queue.notify_media_change(exhibition=exhibition)
            assert enqueue.await_args is not None
            assert set(enqueue.await_args.args[0]) == {first, second}
        await worker.run_worker()
        assert dispatch.await_args is not None
        assert set(dispatch.await_args.args[0]) == {first, second}
        await asyncio.gather(*(worker.process_one(storage, key) for key in (first, first, second)))
        await worker.process_one(storage, first)
        assert draw.await_count == 2
        old, cleanup = await current()
        assert cleanup is None
        with patch.object(queue, "send_jobs") as unchanged:
            await queue.notify_media_change(exhibition=exhibition)
            unchanged.assert_awaited_once_with([])
        async with factory.begin() as db:
            await db.execute(text("update exhibitions set logo_path='new-logo'"))
        with patch.object(queue, "send_jobs") as updated:
            await queue.notify_media_change(exhibition=exhibition)
            assert updated.await_args is not None
            assert set(updated.await_args.args[0]) == {first, second}
        draw.side_effect = RuntimeError("interrupted")
        with pytest.raises(RuntimeError, match="interrupted"):
            await worker.process_one(storage, first)
        live, staged = await current()
        assert live == old and staged and live != staged
        storage.delete_exhibition_media.assert_not_awaited()
        await expire()
        draw.side_effect = None
        draw.return_value = 12

        async def fail_old(path: str) -> None:
            if path.startswith(old + "/"):
                raise RuntimeError("retirement")

        storage.delete_exhibition_media.side_effect = fail_old
        with pytest.raises(RuntimeError, match="retirement"):
            await worker.process_one(storage, first)
        new, cleanup = await current()
        assert new not in (old, staged) and cleanup == old
        await expire()
        storage.delete_exhibition_media.side_effect = None
        draw.reset_mock()
        await worker.process_one(storage, first)
        draw.assert_not_awaited()
        assert await current() == (new, None)
        async with factory.begin() as db:
            await db.execute(text("update exhibition_submissions set status='removed' where submission_id=:id"), {"id": first})
        await worker.process_one(storage, first)
        storage.delete_exhibition_media.assert_any_await(f"{new}/image.webp")
        async with factory() as db:
            assert await db.scalar(text(worker.ONE), {"id": first}) is None
    await engine.dispose()
