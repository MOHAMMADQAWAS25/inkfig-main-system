import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from src.app.services.media_jobs import PublicationJobs
from src.entities.exceptions.works import UnsupportedWorkFileError, WorkNotFoundError
from src.entities.media_jobs import MediaJob
from src.interface.api.routes.works import publication_status, publish


def test_schedule_once_and_owner_only() -> None:
    work, owner, key = uuid4(), uuid4(), uuid4()
    store, send = AsyncMock(), AsyncMock()
    jobs = PublicationJobs(store, send)
    job = MediaJob(work, key, "image", "queued", owner, should_dispatch=True)
    store.schedule.side_effect = [job, MediaJob(work, key, "image", "processing", owner), None]
    for _ in range(2):
        response = asyncio.run(publish(work, AsyncMock(), owner, jobs, True))
        assert response is not None and response.status_code == 202
    send.assert_awaited_once_with(job)
    with pytest.raises(WorkNotFoundError):
        asyncio.run(jobs.submit(work, uuid4()))
    store.status.return_value = None
    other = uuid4()
    with pytest.raises(HTTPException) as error:
        asyncio.run(publication_status(work, other, jobs))
    assert error.value.status_code == 404
    store.status.assert_awaited_once_with(work, other)


@pytest.mark.parametrize("result", ["pending_review", None])
def test_process_once(result: str | None) -> None:
    work, owner, key = uuid4(), uuid4(), uuid4()
    store, process = AsyncMock(), AsyncMock(return_value=result)
    jobs = PublicationJobs(store, AsyncMock())
    store.claim.side_effect = [MediaJob(work, key, "video", "processing", owner), None]
    for _ in range(2):
        asyncio.run(jobs.process(key, "video", 1, process))
    process.assert_awaited_once_with(work, owner)
    store.finish.assert_awaited_once_with(key, result or "published")


@pytest.mark.parametrize("attempt", [1, 5])
def test_transient_error(attempt: int) -> None:
    store, key = AsyncMock(), uuid4()
    store.claim.return_value = MediaJob(uuid4(), key, "image", "processing", uuid4())
    with pytest.raises(RuntimeError):
        asyncio.run(PublicationJobs(store, AsyncMock()).process(
            key, "image", attempt, AsyncMock(side_effect=RuntimeError)))
    assert store.finish.await_args.args[1] == ("queued" if attempt < 5 else "failed")


def test_invalid_image_is_terminal() -> None:
    store, key = AsyncMock(), uuid4()
    store.claim.return_value = MediaJob(uuid4(), key, "image", "processing", uuid4())
    asyncio.run(PublicationJobs(store, AsyncMock()).process(
        key, "image", 1, AsyncMock(side_effect=UnsupportedWorkFileError)))
    assert store.finish.await_args.args[:3] == (key, "failed", 422)
