"""SQS entry point. Each delivery contains only a random job UUID."""
import asyncio
from typing import Any
from uuid import UUID

from src.app.services.media_jobs import PublicationJobs
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.publication_queue import dispatch
from src.infrastructure.repositories.media_jobs import SqlJobStore
from src.interface.dependencies.works import get_work_service
from src.infrastructure.integrations.r2_video_storage import work_storage
from src.infrastructure.repositories import rejected_media


async def run(event: dict[str, Any]) -> None:
    settings = get_settings()
    async with get_session_factory()() as db:
        store = SqlJobStore(db)
        if event.get("source") == "aws.events":
            for job in await store.recover():
                await dispatch(job)
            await rejected_media.cleanup(db, work_storage(settings))
            await get_work_service(db, settings).repair_missing_embeddings()
            return
        record, = event["Records"]
        if record["eventSource"] != "aws:sqs":
            raise ValueError("Expected a publication job")
        await PublicationJobs(store, dispatch).process(
            UUID(record["body"]), settings.media_job_kind,
            int(record["attributes"]["ApproximateReceiveCount"]),
            get_work_service(db, settings).publish,
        )


def handler(event: dict[str, Any], context: Any) -> None:
    asyncio.run(run(event))
