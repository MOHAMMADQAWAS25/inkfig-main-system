"""Operator-only archive path for a regular post. Default is a read-only check."""
import argparse
import asyncio
from uuid import UUID

from sqlalchemy import text

from src.entities.work_video_rules import R2_STAGING_BUCKET, R2_VIDEO_PREFIX
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.r2_video_storage import work_storage


async def hide(work_id: UUID, apply: bool) -> None:
    if get_settings().media_storage_mode != "r2":
        raise ValueError("Operator hide requires R2 mode")
    async with get_session_factory()() as db:
        query = """select storage_path from public.works w
                   where w.work_id=:id and w.status='published'
                     and exists(select 1 from inkfig_internal.regular_work_ids a where a.work_id=w.work_id)"""
        path = await db.scalar(text(query + (" for update" if apply else "")), {"id": work_id})
        if path is None:
            raise ValueError("No published regular post matched")
        if not apply:
            print("Eligible regular work. No changes.")
            return
        await work_storage(get_settings()).archive_public(path)
        await db.execute(text("""
            update public.works set status='archived', media=null,
                storage_bucket=:bucket, storage_path=:path where work_id=:id
        """), {"id": work_id, "bucket": R2_STAGING_BUCKET if path.startswith(R2_VIDEO_PREFIX) else "works-review",
               "path": "retired/" + (path if path.startswith(R2_VIDEO_PREFIX) else "artworks/" + path)})
        await db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work_id", type=UUID)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    asyncio.run(hide(args.work_id, args.apply))
