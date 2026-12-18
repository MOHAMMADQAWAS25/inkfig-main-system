"""SQS entry point. Each delivery contains only a random job UUID."""
import asyncio
import logging
from typing import Any
from uuid import UUID

from src.app.services.media_jobs import PublicationJobs
from src.app.services.media_processing import stage
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.publication_queue import dispatch
from src.infrastructure.repositories.media_jobs import SqlJobStore
from src.interface.dependencies.works import get_work_service
from src.infrastructure.integrations.r2_video_storage import work_storage
from src.infrastructure.repositories import rejected_media, media_erasure
from src.infrastructure.integrations.r2_images import R2ImageStorage


async def _check_web(work_id: UUID | None, context: Any) -> None:
    settings = get_settings()
    if not settings.web_detection_enabled or settings.media_job_kind != "image":
        return
    try:
        from src.app.services.web_checks import check_next
        if settings.serpapi_web_detection:
            from src.infrastructure.integrations.serpapi_lens import detect
        else:
            from src.infrastructure.integrations.google_vision import detect
        from src.infrastructure.integrations.r2_images import R2ImageStorage
        from src.infrastructure.repositories.web_checks import SqlWebStore

        async with get_session_factory()() as db:
            for _ in range(5 if work_id is None else 1):
                if context and context.get_remaining_time_in_millis() < 40000:
                    break
                async with asyncio.timeout(35):
                    if not await check_next(SqlWebStore(db), R2ImageStorage(settings).read_private_source,
                                            detect, work_id):
                        break
    except Exception:
        logging.getLogger(__name__).warning("Web check deferred to scheduled recovery")


async def run(event: dict[str, Any], context: Any = None) -> None:
    settings = get_settings()
    async with get_session_factory()() as db:
        if event.get("source") == "inkfig.cleanup":
            if settings.media_job_kind == "image" and settings.media_storage_mode == "r2":
                await media_erasure.schedule(db)
            return
        store = SqlJobStore(db)
        if event.get("source") == "aws.events":
            for job in await store.recover():
                await dispatch(job)
            await rejected_media.cleanup(db, work_storage(settings))
            await get_work_service(db, settings).repair_missing_embeddings()
            await _check_web(None, context)
            return
        record, = event["Records"]
        if record["eventSource"] != "aws:sqs":
            raise ValueError("Expected a publication job")
        if record["body"].startswith(("erase:", "assets:")):
            if settings.media_job_kind != "image" or settings.media_storage_mode != "r2":
                raise ValueError("Unexpected deletion queue")
            kind, key = record["body"].split(":", 1)
            operation = media_erasure.erase if kind == "erase" else media_erasure.assets
            await operation(db, R2ImageStorage(settings), UUID(key))
            return
        with stage("publication.total"):
            published = await PublicationJobs(store, dispatch).process(
                UUID(record["body"]), settings.media_job_kind,
                int(record["attributes"]["ApproximateReceiveCount"]),
                get_work_service(db, settings).publish,
            )
    if published and settings.media_job_kind == "image" and settings.web_detection_enabled:
        with stage("photo.web_check"):
            await _check_web(published, context)


def handler(event: dict[str, Any], context: Any) -> None:
    asyncio.run(run(event, context))
