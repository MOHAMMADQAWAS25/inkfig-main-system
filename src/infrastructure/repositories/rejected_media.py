"""Durable deletion requests for flagged, independently stored exhibition uploads."""
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.exhibitions import ExhibitionError
from src.entities.work_video_rules import R2_STAGING_BUCKET, R2_VIDEO_PREFIX
from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage

log = logging.getLogger(__name__)


def owned_key(path: str, owner: UUID, work: UUID, bucket: str) -> bool:
    base = f"{owner}/{work}"
    if bucket == R2_STAGING_BUCKET:
        return path in {f"{R2_VIDEO_PREFIX}{base}.mp4", f"{R2_VIDEO_PREFIX}{base}.webm"}
    return bucket == "works-review" and path in {
        base + ext for ext in (".jpg", ".jpeg", ".webp", ".png", ".gif")
    }


async def enqueue(db: AsyncSession, storage: SupabaseWorkStorage, exhibition: UUID,
                  submission: UUID) -> None:
    if not isinstance(storage, R2ImageStorage):
        raise ExhibitionError(409, "Private media deletion is unavailable.")
    row = (await db.execute(text("""
        select w.work_id,w.owner_user_id,w.storage_path,w.storage_bucket
        from public.exhibition_submissions s
        join public.works w on w.work_id=s.work_id and w.owner_user_id=s.user_id
          and w.upload_exhibition_id=s.exhibition_id
        join public.work_content_reviews r on r.work_id=w.work_id and r.scope='exhibition'
          and r.status='pending' and r.owner_user_id=w.owner_user_id
        where s.exhibition_id=:eid and s.submission_id=:sid and s.status='pending'
          and not exists (select 1 from public.exhibition_submissions x
                          where x.work_id=w.work_id and x.submission_id<>s.submission_id)
          and not exists (select 1 from public.works x
                          where x.storage_path=w.storage_path and x.work_id<>w.work_id)
        for update of s,w,r
    """), {"eid": exhibition, "sid": submission})).mappings().first()
    if not row or not owned_key(row["storage_path"], row["owner_user_id"], row["work_id"], row["storage_bucket"]):
        raise ExhibitionError(409, "Only flagged private exhibition uploads can be deleted on rejection.")
    await db.execute(text("""
        insert into inkfig_internal.exhibition_media_deletions
            (work_id,owner_user_id,storage_path,storage_bucket)
        values (:work_id,:owner_user_id,:storage_path,:storage_bucket)
    """), dict(row))
    for table in ("work_video_frame_embeddings", "work_embeddings", "work_tags"):
        await db.execute(text(f"delete from public.{table} where work_id=:work"),
                         {"work": row["work_id"]})


async def cleanup(db: AsyncSession, storage: SupabaseWorkStorage, work: UUID | None = None) -> None:
    """Run after the decision commits. A failed or interrupted delete stays retryable."""
    if not isinstance(storage, R2ImageStorage):
        return
    try:
        jobs = (await db.execute(text("""
            update inkfig_internal.exhibition_media_deletions
            set attempted_at=clock_timestamp()
            where work_id in (
                select work_id from inkfig_internal.exhibition_media_deletions
                where cause='sensitive' and media_deleted_at is null and (cast(:work as uuid) is null or work_id=:work)
                  and (attempted_at is null or attempted_at < now() - interval '2 minutes')
                order by attempted_at nulls first, requested_at limit 3 for update skip locked
            ) returning work_id, owner_user_id, storage_path, storage_bucket
        """), {"work": work})).mappings().all()
        await db.commit()
        for job in jobs:
            if not owned_key(job["storage_path"], job["owner_user_id"], job["work_id"], job["storage_bucket"]):
                log.error("Skipped invalid exhibition deletion key for %s", job["work_id"])
                continue
            try:
                await storage.delete_rejected_exhibition(job["storage_path"])
            except Exception:
                log.warning("Exhibition media deletion needs retry for %s", job["work_id"])
                continue
            await db.execute(text("""
                update inkfig_internal.exhibition_media_deletions set media_deleted_at=clock_timestamp()
                where work_id=:work
            """), {"work": job["work_id"]})
            await db.commit()
    except Exception:
        await db.rollback()
        log.error("Exhibition media cleanup deferred to the next scheduled run")
