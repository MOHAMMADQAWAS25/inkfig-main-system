import asyncio
import logging

from src.entities.media_jobs import MediaJob
from src.infrastructure.config.settings import get_settings
from src.infrastructure.integrations.watermark_queue import _send

logger = logging.getLogger(__name__)


async def dispatch(job: MediaJob) -> None:
    settings = get_settings()
    url = settings.video_queue_url if job.kind == "video" else settings.image_queue_url
    try:
        await asyncio.to_thread(_send, url, [job.job_id])
    except Exception:
        # The committed outbox row will be sent again by the repair schedule.
        logger.error("Upload dispatch deferred for job %s", job.job_id)
