import asyncio
import logging
from contextlib import nullcontext
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from PIL import Image
from sqlalchemy import text
from sqlalchemy.engine import RowMapping

from src.entities.work_video_rules import poster_path
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.exhibition_watermark import (
    LOGO_RENDER_VERSION,
    PREVIEW_CHECKED_VERSION,
    PREVIEW_READY_VERSION,
    PREVIEW_WIDTHS,
    RENDER_VERSION,
    render_exhibition_image,
    render_exhibition_previews,
    render_exhibition_video,
)
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, work_storage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.integrations.watermark_queue import send_jobs


# Use the same eligibility rules for queue delivery and scheduled repair.
def _candidates(single: bool) -> str:
    submission_filter = "and s.submission_id=:id" if single else ""
    media_filter = "where submission_id=:id" if single else ""
    return f"""
with desired as (
    select s.submission_id, e.logo_path, e.name, w.storage_path, w.mime_type,
           case when e.logo_path is null then {RENDER_VERSION} else {LOGO_RENDER_VERSION} end render_target
    from exhibition_submissions s
    join exhibitions e using (exhibition_id)
    join works w using (work_id)
    -- Temporary account and exhibition restrictions affect reads, not render retention.
    where w.status = 'published' {submission_filter}
      and (s.status = 'approved' or (s.status = 'pending' and w.mime_type like 'video/%'))
)
select coalesce(m.submission_id,d.submission_id) submission_id, d.logo_path, d.name,
       d.storage_path, d.mime_type, m.object_prefix, m.cleanup_prefix, d.render_target,
       m.ready, m.render_version, d.submission_id is null as obsolete,
       (m.ready and m.render_version >= d.render_target
                and m.exhibition_name is not distinct from d.name) current_render,
       (d.submission_id is null or m.logo_path is distinct from d.logo_path) stale
from desired d full join (select * from exhibition_media {media_filter}) m using (submission_id)
where m.submission_id is null
   or (m.retry_at <= now() and (
       m.cleanup_prefix is not null or not m.ready or m.exhibition_name is distinct from d.name
       or m.render_version < d.render_target + {PREVIEW_CHECKED_VERSION - RENDER_VERSION}
       or d.submission_id is null or m.logo_path is distinct from d.logo_path
   ))
order by coalesce(m.retry_at, now()), coalesce(m.submission_id,d.submission_id)
limit {1 if single else 500}
"""


CANDIDATE = _candidates(False)
ONE = _candidates(True)


async def _delete_render(storage: R2VideoWorkStorage, prefix: str) -> None:
    for name in ("image.webp", "video.mp4", "video.webm", *(f"previews/{width}.webp" for width in PREVIEW_WIDTHS)):
        await storage.delete_exhibition_media(f"{prefix}/{name}")


async def _render(storage: R2VideoWorkStorage, row: RowMapping, prefix: str) -> int:
    path, mime = row["storage_path"], row["mime_type"]
    is_video = mime.startswith("video/")
    image_key = f"{prefix}/image.webp"
    if row["current_render"] and not row["stale"]:
        image = await storage.read_exhibition_image(image_key)
    else:
        read = (storage.read_private_source if get_settings().media_storage_mode == "r2"
                else storage.read_published_source)
        source = await read(poster_path(path) if is_video else path)
        video_source = await read(path) if is_video else None

        logo_data = None
        if row["logo_path"]:
            settings = get_settings()
            from src.infrastructure.integrations.r2_images import R2ImageStorage
            logos = (R2ImageStorage(settings, "exhibitions") if settings.media_storage_mode == "r2"
                     else SupabaseWorkStorage(settings.supabase_url, settings.supabase_secret_key, "exhibition-banners"))
            logo_data = await logos.download_image(row["logo_path"])

        def render() -> tuple[bytes, bytes | None]:
            with (
                Image.open(Path(__file__).with_name("inkfig-logo.png")) as logo,
                Image.open(BytesIO(source)) as artwork,
                (Image.open(BytesIO(logo_data)) if logo_data else nullcontext()) as exhibition_logo,
            ):
                image = render_exhibition_image(artwork, logo, row["name"], exhibition_logo)
                video = render_exhibition_video(video_source, mime, logo, row["name"], exhibition_logo) if video_source else None
                return image, video

        image, video = await asyncio.to_thread(render)
        await storage.put_exhibition_media(image_key, image, "image/webp")
        if video is not None:
            await storage.put_exhibition_media(f"{prefix}/video.{mime.split('/')[1]}", video, mime)
    version = row["render_target"]
    previews = await asyncio.to_thread(render_exhibition_previews, image)
    for width, preview in previews:
        await storage.put_exhibition_media(f"{prefix}/previews/{width}.webp", preview, "image/webp")
    preview_version = PREVIEW_READY_VERSION if previews else PREVIEW_CHECKED_VERSION
    version += preview_version - RENDER_VERSION
    return int(version)


async def _claim(submission: UUID) -> tuple[RowMapping, str] | None:
    # Only hold a DB connection for the claim. The committed lease lasts longer
    # than a worker invocation (105s), but less than SQS redelivery (630s).
    async with get_session_factory().begin() as db:
        params = {"id": submission}
        await db.execute(text(
            "select pg_advisory_xact_lock(87293, hashtext(cast(:id as text)))"
        ), {"id": str(submission)})
        row = (await db.execute(text(ONE), params)).mappings().first()
        if row is None:
            return None
        prefix = row["object_prefix"] or f"{submission}/{uuid4()}"
        if not row["object_prefix"]:
            await db.execute(text("""
                insert into exhibition_media(submission_id, logo_path, object_prefix)
                values (:id, :logo, :prefix)
            """), {**params, "logo": row["logo_path"], "prefix": prefix})
        await db.execute(text("""
            update exhibition_media set retry_at=clock_timestamp() + interval '3 minutes'
            where submission_id=:id
        """), params)
        return row, prefix


async def process_one(storage: R2VideoWorkStorage, submission: UUID) -> None:
    claim = await _claim(submission)
    if claim is None:
        return
    row, prefix = claim
    params = {"id": submission}
    factory = get_session_factory()
    if row["cleanup_prefix"]:
        # Interrupted staging or retirement. Never target the live prefix.
        await _delete_render(storage, row["cleanup_prefix"])
        async with factory.begin() as db:
            await db.execute(text("update exhibition_media set cleanup_prefix=null where submission_id=:id"), params)

    old = row["object_prefix"]
    if row["obsolete"]:
        await _delete_render(storage, old)
        async with factory.begin() as db:
            await db.execute(text("delete from exhibition_media where submission_id=:id"), params)
    elif (not row["stale"] and row["current_render"] and
          row["render_version"] >= row["render_target"] + PREVIEW_CHECKED_VERSION - RENDER_VERSION):
        # A previous swap succeeded, but removing the retired files failed.
        async with factory.begin() as db:
            await db.execute(text("update exhibition_media set retry_at=now() where submission_id=:id"), params)
    else:
        replace = bool(row["ready"] and (row["stale"] or not row["current_render"]))
        if replace:
            prefix = f"{submission}/{uuid4()}"
            async with factory.begin() as db:
                await db.execute(text("""
                    update exhibition_media set cleanup_prefix=:prefix where submission_id=:id
                """), {**params, "prefix": prefix})
        version = await _render(storage, row, prefix)
        async with factory.begin() as db:
            await db.execute(text("""
                update exhibition_media set ready=true, render_version=:version, exhibition_name=:name,
                    logo_path=:logo, object_prefix=:prefix, cleanup_prefix=:retired,
                    retry_at=case when :retiring then retry_at else now() end
                where submission_id=:id
            """), {**params, "version": version, "name": row["name"], "logo": row["logo_path"],
                   "prefix": prefix, "retired": old if replace else None, "retiring": replace})
        if replace:
            await _delete_render(storage, old)
            async with factory.begin() as db:
                await db.execute(text("""
                    update exhibition_media set cleanup_prefix=null, retry_at=now() where submission_id=:id
                """), params)

    # A second edit, withdrawal or block may have arrived during this lease.
    async with factory() as db:
        changed = await db.scalar(text(ONE), params)
    if changed:
        await send_jobs([submission])


async def run_worker(submission: UUID | None = None) -> None:
    if submission is None:
        async with get_session_factory()() as db:
            ids = (await db.execute(text(CANDIDATE))).scalars().all()
        await send_jobs(ids)
        return
    storage = work_storage(get_settings())
    if not isinstance(storage, R2VideoWorkStorage):
        raise RuntimeError("Watermark jobs require R2 storage")
    await process_one(storage, submission)


def handler(event: dict[str, Any], context: Any) -> None:
    if event.get("source") == "aws.events":
        asyncio.run(run_worker())
        return
    record, = event["Records"]
    if record["eventSource"] != "aws:sqs":
        raise ValueError("Expected an SQS watermark job")
    submission = UUID(record["body"])
    try:
        asyncio.run(run_worker(submission))
    except Exception as error:
        # Keep the SQS retry and dead-letter contract. Do not log media URLs or payloads.
        logging.getLogger(__name__).error(
            "Watermark failed submission=%s attempt=%s error=%s cause=%s",
            submission, record.get("attributes", {}).get("ApproximateReceiveCount", "unknown"),
            type(error).__name__, type(error.__cause__ or error).__name__,
        )
        raise
