"""Manual, repeatable backfill. Without --apply only count eligible rows."""
import argparse
import asyncio
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.content_review import CONTENT_REVIEW_BUCKET
from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, R2_STAGING_BUCKET, R2_VIDEO_PREFIX
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, work_storage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.integrations.work_video import read_video_duration_ms


# Drafts that are still uploading may have a mutable staging object. Only include
# drafts held for review, whose original was already copied to a private key.
ELIGIBLE = """
    w.video_duration_ms IS NULL AND w.mime_type IN ('video/mp4', 'video/webm')
    AND (w.status = 'published' OR (w.status = 'draft' AND EXISTS (
        SELECT 1 FROM public.work_content_reviews r
        WHERE r.work_id = w.work_id AND r.scope = 'public' AND r.status = 'pending'
    )))
"""


@dataclass(frozen=True)
class Source:
    work_id: UUID
    storage_path: str
    storage_bucket: str
    mime_type: str
    status: str


async def original(source: Source, storage: SupabaseWorkStorage,
                   review: SupabaseWorkStorage, public_bucket: str) -> bytes:
    path = source.storage_path
    if path.startswith(R2_VIDEO_PREFIX):
        if not isinstance(storage, R2VideoWorkStorage):
            raise RuntimeError("Missing R2 settings")
        if source.storage_bucket == R2_PUBLISHED_BUCKET:
            return await storage.read_published_source(path)
        if source.storage_bucket == R2_STAGING_BUCKET:
            if source.status == "published":
                return await storage.read_private_source(path)
            return await storage.read_review_source(path)
    elif source.storage_bucket == public_bucket:
        return await storage.download_image(path)
    elif source.storage_bucket == CONTENT_REVIEW_BUCKET:
        return await review.download_image(path)
    raise ValueError("Unrecognized video bucket")


async def store_duration(session: AsyncSession, source: Source, duration_ms: int) -> bool:
    # A reviewer or another invocation might have changed the row during the read.
    async with session.begin():
        updated = await session.scalar(text(f"""
            UPDATE public.works AS w SET video_duration_ms = :duration
            WHERE w.work_id = :id AND w.storage_path = :path AND w.storage_bucket = :bucket
              AND w.mime_type = :mime AND w.status = :status AND {ELIGIBLE}
            RETURNING work_id
        """), {"id": source.work_id, "path": source.storage_path, "bucket": source.storage_bucket,
               "mime": source.mime_type, "status": source.status, "duration": duration_ms})
    return updated is not None


async def run(apply: bool) -> None:
    settings = get_settings()
    async with get_session_factory()() as session:
        if not apply:
            count = await session.scalar(text(f"SELECT count(*) FROM public.works w WHERE {ELIGIBLE}"))
            print(f"Eligible videos: {count}. Pass --apply to fill missing durations.")
            return
        storage = work_storage(settings)
        review = SupabaseWorkStorage(settings.supabase_url, settings.supabase_secret_key, CONTENT_REVIEW_BUCKET)
        after: UUID | None = None
        updated = skipped = failed = 0
        while True:
            # Do not hold a database connection during remote storage reads.
            async with session.begin():
                rows = (await session.execute(text(f"""
                    SELECT work_id, storage_path, storage_bucket, mime_type, status
                    FROM public.works w WHERE {ELIGIBLE}
                      AND (CAST(:after AS uuid) IS NULL OR work_id > CAST(:after AS uuid))
                    ORDER BY work_id LIMIT 25
                """), {"after": after})).mappings().all()
            if not rows:
                break
            for row in rows:
                source = Source(**row)
                after = source.work_id
                try:
                    data = await original(source, storage, review, settings.works_bucket)
                    duration = await asyncio.to_thread(read_video_duration_ms, data, source.mime_type)
                    if await store_duration(session, source, duration):
                        updated += 1
                    else:
                        skipped += 1
                except Exception as error:
                    failed += 1
                    print(f"Failed {source.work_id} ({type(error).__name__})")
        print(f"Updated {updated}, skipped {skipped}, failed {failed}")
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Read original videos and update NULL durations")
    asyncio.run(run(parser.parse_args().apply))
