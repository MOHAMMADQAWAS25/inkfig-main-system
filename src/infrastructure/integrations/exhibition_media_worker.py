import asyncio
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import uuid4

from PIL import Image
from sqlalchemy import text

from src.entities.work_video_rules import poster_path
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.exhibition_watermark import (
    RENDER_VERSION,
    render_exhibition_image,
    render_exhibition_video,
)
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, work_storage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage

CANDIDATE = f"""
with desired as (
    select s.submission_id, e.banner_path, w.storage_path, w.mime_type
    from exhibition_submissions s
    join exhibitions e using (exhibition_id)
    join works w using (work_id)
    join user_accounts owner on owner.user_id = w.owner_user_id and owner.account_status = 'active'
    where w.status = 'published'
      and not exists(select 1 from exhibition_blocks b
                     where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)
      and (s.status = 'approved' or (s.status = 'pending' and w.mime_type like 'video/%'))
)
select coalesce(m.submission_id,d.submission_id) submission_id, d.banner_path,
       d.storage_path, d.mime_type, m.object_prefix,
       (d.submission_id is null or m.banner_path is distinct from d.banner_path) stale
from desired d full join exhibition_media m using (submission_id)
where m.submission_id is null
   or (m.retry_at <= now() and (
       not m.ready or m.render_version < {RENDER_VERSION}
       or d.submission_id is null or m.banner_path is distinct from d.banner_path
   ))
order by coalesce(m.retry_at, now()), coalesce(m.submission_id,d.submission_id)
limit 1
"""


async def process_one(storage: R2VideoWorkStorage, banners: SupabaseWorkStorage) -> None:
    async with get_session_factory()() as db:
        row = (await db.execute(text(CANDIDATE))).mappings().first()
        if row is None:
            return
        submission_id, prefix = row["submission_id"], row["object_prefix"]
        if prefix is None:
            prefix = f"{submission_id}/{uuid4()}"
            await db.execute(text("""
                insert into exhibition_media(submission_id, banner_path, object_prefix)
                values (:id, :banner, :prefix)
            """), {"id": submission_id, "banner": row["banner_path"], "prefix": prefix})
        await db.execute(text("""
            update exhibition_media set retry_at=now() + interval '8 minutes'
            where submission_id=:id
        """), {"id": submission_id})
        await db.commit()

        if row["object_prefix"] and row["stale"]:
            for name in ("image.webp", "video.mp4", "video.webm"):
                await storage.delete_exhibition_media(f"{prefix}/{name}")
            await db.execute(text("delete from exhibition_media where submission_id=:id"),
                             {"id": submission_id})
        else:
            path, mime = row["storage_path"], row["mime_type"]
            is_video = mime.startswith("video/")
            source = await storage.read_published_source(poster_path(path) if is_video else path)
            banner_source = await banners.download_image(row["banner_path"]) if row["banner_path"] else None
            video_source = await storage.read_published_source(path) if is_video else None

            def render() -> tuple[bytes, bytes | None]:
                with (
                    Image.open(Path(__file__).with_name("inkfig-logo.png")) as logo,
                    Image.open(BytesIO(source)) as artwork,
                ):
                    banner = None
                    if banner_source is not None:
                        with Image.open(BytesIO(banner_source)) as uploaded_banner:
                            banner = uploaded_banner.copy()
                    image = render_exhibition_image(artwork, logo, banner)
                    video = render_exhibition_video(video_source, mime, logo, banner) if video_source else None
                    return image, video

            image, video = await asyncio.to_thread(render)
            await storage.put_exhibition_media(f"{prefix}/image.webp", image, "image/webp")
            if video is not None:
                await storage.put_exhibition_media(f"{prefix}/video.{mime.split('/')[1]}", video, mime)
            await db.execute(text("""
                update exhibition_media set ready=true, retry_at=now(), render_version=:version
                where submission_id=:id
            """), {"id": submission_id, "version": RENDER_VERSION})
        await db.commit()


async def run_worker() -> None:
    settings = get_settings()
    storage = work_storage(settings)
    if not isinstance(storage, R2VideoWorkStorage):
        return
    banners = SupabaseWorkStorage(
        settings.supabase_url, settings.supabase_secret_key, "exhibition-banners"
    )
    # Keep the worker single-flight across scheduled deliveries and AWS retries.
    async with get_session_factory()() as lock_session:
        acquired = await lock_session.scalar(text("select pg_try_advisory_xact_lock(87293, 1)"))
        if acquired:
            await process_one(storage, banners)


def handler(event: dict[str, Any], context: Any) -> None:
    asyncio.run(run_worker())
