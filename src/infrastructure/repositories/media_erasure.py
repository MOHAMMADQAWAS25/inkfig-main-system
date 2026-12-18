"""Durable R2 cleanup. Queue messages carry identifiers only, never object paths."""
import asyncio
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.exceptions.works import StorageDeleteError
from src.infrastructure.config.settings import get_settings
from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.infrastructure.integrations.r2_objects import PUBLIC, PRIVATE
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.rejected_media import owned_key

log = logging.getLogger(__name__)
JOBS = "inkfig_internal.exhibition_media_deletions"


async def before_post_delete(db: AsyncSession, storage: SupabaseWorkStorage, work: UUID) -> None:
    if not isinstance(storage, R2ImageStorage):
        return
    queued = await db.scalar(text(f"""
        insert into {JOBS} (work_id,owner_user_id,storage_path,storage_bucket,cause)
        select work_id,owner_user_id,storage_path,storage_bucket,'regular' from public.works w
        where w.work_id=:id and exists(select from inkfig_internal.regular_work_ids r where r.work_id=w.work_id)
          and not exists(select from public.works x where x.work_id<>w.work_id and x.storage_path=w.storage_path)
        returning work_id
    """), {"id": work})
    if not queued:
        raise StorageDeleteError


async def after_post_delete(db: AsyncSession, storage: SupabaseWorkStorage, work: UUID) -> None:
    if isinstance(storage, R2ImageStorage):
        try:
            await erase(db, storage, work)
        except Exception:
            await db.rollback()
            log.warning("Post deletion committed. Storage cleanup will retry for %s", work)


async def wake(db: AsyncSession, storage: SupabaseWorkStorage, renders: list[UUID] | None = None) -> None:
    if not isinstance(storage, R2ImageStorage):
        return
    try:
        await schedule(db)
        if renders:
            from src.infrastructure.integrations.watermark_queue import send_jobs
            await send_jobs(renders)
    except Exception:
        await db.rollback()
        log.warning("Media deletion dispatch deferred to reconciliation")


async def schedule(db: AsyncSession) -> None:
    # Freezing also closes all pending entries. A withdrawal of an approved entry
    # does not qualify until an actual removal decision has been committed.
    if await db.scalar(text("""
        select exists(select from public.exhibitions e
          where coalesce(e.event_ends_at,e.event_at+interval '24 hours')<=now()
          and not exists(select from inkfig_internal.final_boards b where b.exhibition_id=e.exhibition_id))
    """)):
        await db.execute(text("select inkfig_internal.freeze_boards()"))
    await db.execute(text(f"""
        insert into {JOBS} (work_id,owner_user_id,storage_path,storage_bucket,cause)
        select work_id,owner_user_id,storage_path,storage_bucket,'ended'
        from inkfig_internal.ended_media order by work_id limit 50 on conflict do nothing
    """))
    due = (await db.execute(text(f"""
        update {JOBS} set dispatched_at=clock_timestamp() where work_id in (
          select work_id from {JOBS} where media_deleted_at is null and cause<>'sensitive'
            and (dispatched_at is null or dispatched_at<now()-interval '5 minutes')
            and (attempted_at is null or attempted_at<now()-interval '2 minutes')
          order by dispatched_at nulls first,requested_at limit 50 for update skip locked
        ) returning work_id
    """))).scalars().all()
    events = (await db.execute(text("""
        select exhibition_id from inkfig_internal.deleted_exhibitions
        where assets_deleted_at is null order by deleted_at limit 10
    """))).scalars().all()
    await db.commit()
    messages = [f"erase:{key}" for key in due]+[f"assets:{key}" for key in events]
    if messages:
        await asyncio.to_thread(_send, messages)


def _send(messages: list[str]) -> None:
    import boto3  # type: ignore[import-untyped]
    sqs = boto3.client("sqs")
    for i in range(0, len(messages), 10):
        result = sqs.send_message_batch(QueueUrl=get_settings().image_queue_url,
            Entries=[{"Id": str(j), "MessageBody": msg} for j,msg in enumerate(messages[i:i+10])])
        if result.get("Failed"):
            raise RuntimeError("Media cleanup dispatch incomplete")


async def erase(db: AsyncSession, storage: R2ImageStorage, work: UUID) -> None:
    params = {"id": work}
    job = (await db.execute(text(f"""
        update {JOBS} set attempted_at=clock_timestamp()
        where work_id=:id and cause<>'sensitive' and media_deleted_at is null
          and (attempted_at is null or attempted_at<now()-interval '2 minutes') returning *
    """), params)).mappings().first()
    if not job:
        await db.commit()
        return
    path = job["storage_path"]
    private = job["storage_bucket"] in ("works-review","inkfig-video-staging")
    expected = "inkfig-video-staging" if path.startswith("r2-video/") else "works-review"
    if not owned_key(path, job["owner_user_id"], work, expected):
        # Older MP4s predate the r2-video prefix.
        if path not in {f"{job['owner_user_id']}/{work}.{ext}" for ext in ("mp4", "webm")}:
            raise StorageDeleteError
    unsafe = await db.scalar(text("""
        select exists(select from exhibition_submissions s join exhibitions e using(exhibition_id)
          where s.work_id=:id and (s.status in ('approved','pending') or
                coalesce(e.event_ends_at,e.event_at+interval '24 hours')>statement_timestamp()))
          or exists(select from works w where (w.storage_path=:path and w.work_id<>:id)
            or (w.work_id=:id and (w.storage_path<>:path or w.owner_user_id<>:owner
                or w.storage_bucket<>:bucket or :regular)))
          or exists(select from inkfig_internal.media_jobs where work_id=:id and state in ('queued','processing'))
    """), dict(params,path=path,owner=job["owner_user_id"],bucket=job["storage_bucket"],regular=job["cause"]=="regular"))
    if unsafe:
        raise StorageDeleteError
    # Keep the exact CDN keys until the purge succeeds, even across partial deletes.
    keys = job["public_keys"]
    if keys is None:
        def public_copies() -> list[str]:
            paths = storage._paths(PUBLIC, storage._key(path))
            # Some migrated exhibition videos also have an obsolete public pair.
            return [key for key in paths if not private or storage.objects.exists(PUBLIC, key)]
        keys = await asyncio.to_thread(public_copies)
        await db.execute(text(f"update {JOBS} set public_keys=:keys where work_id=:id"),dict(params,keys=keys))
    await db.commit()
    if keys:
        for key in keys:
            await asyncio.to_thread(storage.objects.delete, PUBLIC, key)
        await storage.objects.purge(keys)
    await storage.delete_rejected_exhibition(path)
    for table in ("work_video_frame_embeddings","work_embeddings","work_tags"):
        await db.execute(text(f"delete from public.{table} where work_id=:id"), params)
    await db.execute(text(f"update {JOBS} set media_deleted_at=clock_timestamp() where work_id=:id"), params)
    await db.commit()


async def assets(db: AsyncSession, storage: R2ImageStorage, exhibition: UUID) -> None:
    row = (await db.execute(text("""
        select banner_path,logo_path,asset_keys from inkfig_internal.deleted_exhibitions
        where exhibition_id=:id and assets_deleted_at is null
    """), {"id": exhibition})).mappings().first()
    if not row:
        return
    keys = row["asset_keys"]
    if keys is None:
        keys = []
        for path in (row["banner_path"],row["logo_path"]):
            if path:
                if not path.startswith(f"{exhibition}/"):
                    raise StorageDeleteError
                if await db.scalar(text("select exists(select from exhibitions where :path in (banner_path,logo_path))"),{"path":path}):
                    continue
                keys.extend(await asyncio.to_thread(storage._paths,PUBLIC,"exhibitions/"+path))
        await db.execute(text("update inkfig_internal.deleted_exhibitions set asset_keys=:keys where exhibition_id=:id"),
                         {"id":exhibition,"keys":keys})
        await db.commit()
    for key in keys:
        await asyncio.to_thread(storage.objects.delete,PUBLIC,key)
        await asyncio.to_thread(storage.objects.delete,PRIVATE,"uploads/"+key)
    if keys:
        await storage.objects.purge(keys)
    await db.execute(text("update inkfig_internal.deleted_exhibitions set assets_deleted_at=now() where exhibition_id=:id"),
                     {"id":exhibition})
    await db.commit()
