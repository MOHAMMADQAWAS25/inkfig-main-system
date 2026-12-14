"""SQS carries submission IDs only. The worker reads authoritative state."""
import asyncio
import logging
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import text

from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory

logger = logging.getLogger(__name__)


def _send(url: str, ids: Sequence[UUID]) -> None:
    import boto3  # type: ignore[import-untyped]
    from botocore.config import Config  # type: ignore[import-untyped]

    client = boto3.client("sqs", config=Config(
        connect_timeout=2, read_timeout=3, retries={"total_max_attempts": 2},
    ))
    for start in range(0, len(ids), 10):
        batch = [{"Id": str(i), "MessageBody": str(key)}
                 for i, key in enumerate(ids[start:start + 10])]
        result = client.send_message_batch(QueueUrl=url, Entries=batch)
        if result.get("Failed"):
            raise RuntimeError("Incomplete watermark dispatch")


async def send_jobs(ids: Sequence[UUID]) -> None:
    if ids:
        await asyncio.to_thread(_send, get_settings().watermark_queue_url, ids)


async def notify_media_change(
    *, submission: UUID | None = None, exhibition: UUID | None = None,
    participant: UUID | None = None,
) -> None:
    """After commit only. Database reconciliation repairs interrupted dispatch."""
    if not get_settings().watermark_queue_url:
        return
    try:
        if submission is not None:
            await send_jobs([submission])
        elif exhibition is not None:
            async with get_session_factory()() as db:
                ids = (await db.execute(text("""
                    select s.submission_id from exhibition_submissions s
                    join works w using (work_id)
                    join exhibitions e using (exhibition_id)
                    left join exhibition_media m using (submission_id)
                    where s.exhibition_id=:id and (cast(:artist as uuid) is null or s.user_id=:artist)
                      and (s.status='approved' or (s.status='pending' and w.mime_type like 'video/%'))
                      and (cast(:artist as uuid) is not null or m.submission_id is null
                           or m.logo_path is distinct from e.logo_path
                           or m.exhibition_name is distinct from e.name)
                """), {"id": exhibition, "artist": participant})).scalars().all()
            await send_jobs(ids)
    except Exception:
        logger.error("Watermark dispatch failed after commit. Scheduled reconciliation will retry.")
