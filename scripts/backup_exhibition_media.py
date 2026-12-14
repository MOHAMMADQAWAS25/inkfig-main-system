"""Read-only source inventory and verified offline backup. No cloud writes."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import text

from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, poster_path
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage

SOURCES = """
select w.work_id::text as id, w.storage_bucket as bucket, w.storage_path as path,
       w.mime_type as mime, w.media, w.file_size, w.upload_exhibition_id::text as exhibition
from public.works w
where (w.upload_exhibition_id is not null
   or exists(select 1 from public.exhibition_submissions s where s.work_id=w.work_id)
   or exists(select 1 from public.exhibition_submission_history h where h.work_id=w.work_id))
  and w.storage_bucket in (:bucket, 'inkfig-video-published')
order by w.work_id
"""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verified(folder: Path) -> dict[str, Any]:
    raw = (folder / "manifest.json").read_bytes()
    if digest(raw) != (folder / "manifest.sha256").read_text():
        raise ValueError("Manifest checksum mismatch")
    manifest: dict[str, Any] = json.loads(raw)
    if manifest["origin"] != get_settings().supabase_url or manifest["account"] != get_settings().r2_account_id:
        raise ValueError("Wrong environment")
    for index, obj in enumerate(manifest["objects"]):
        data = (folder / str(index)).read_bytes()
        if not data or digest(data) != obj["sha256"] or len(data) != obj["size"]:
            raise ValueError(f"Backup integrity failure at object {index}")
    return manifest


async def source_keys(db: Any, r2: Any, bucket: str, path: str) -> set[str]:
    if bucket == R2_PUBLISHED_BUCKET:
        result = await asyncio.to_thread(r2.list_objects_v2, Bucket=bucket, Prefix=path)
        if result.get("IsTruncated"):
            raise ValueError("Incomplete R2 inventory")
        keys = {o["Key"] for o in result.get("Contents", [])}
    else:
        keys = set((await db.execute(text("""
            select name from storage.objects where bucket_id=:bucket and starts_with(name,:path)
        """), {"bucket": bucket, "path": path})).scalars())
    return keys


async def backup(folder: Path) -> None:
    settings = get_settings()
    if not all((settings.supabase_url, settings.supabase_secret_key, settings.r2_account_id,
                settings.r2_access_key_id, settings.r2_secret_access_key)):
        raise ValueError("Missing backup configuration")
    if Path(__file__).resolve().parents[1] in folder.resolve().parents:
        raise ValueError("Use a protected directory outside the repository")
    folder.mkdir(mode=0o700, exist_ok=False)
    r2 = R2VideoWorkStorage(settings)._client()
    objects: list[dict[str, Any]] = []
    async with get_session_factory()() as db:
        await db.execute(text("set transaction isolation level repeatable read, read only"))
        rows = [dict(r) for r in (await db.execute(text(SOURCES), {"bucket": settings.works_bucket})).mappings()]
        for row in rows:
            path, bucket = row["path"], row["bucket"]
            if not path or ".." in path.split("/") or path.startswith("/"):
                raise ValueError("Invalid source path")
            required = {path}
            image = path
            if row["mime"].startswith("video/"):
                image = poster_path(path)
                required.add(image)
            for size in (row["media"] or {}).get("sizes", []):
                required.add(f"{image}.feed-{int(size['w'])}.webp")
            keys = await source_keys(db, r2, bucket, path)
            if not required <= keys:
                raise ValueError("Missing source files. Do not switch.")
            for key in sorted(keys):
                if key not in required and not key.startswith(image + ".feed-"):
                    raise ValueError("Unexpected file in artwork prefix")
                objects.append({"key": key, "bucket": bucket, "id": row["id"]})

    async def fetch(client: httpx.AsyncClient, index: int, obj: dict[str, Any]) -> None:
        async with limit:
            if obj["bucket"] == R2_PUBLISHED_BUCKET:
                def read() -> tuple[bytes, str]:
                    source = r2.get_object(Bucket=obj["bucket"], Key=obj["key"])
                    with source["Body"] as stream:
                        return stream.read(), source["ContentType"]
                data, mime = await asyncio.to_thread(read)
            else:
                res = await client.get(f"{settings.supabase_url}/storage/v1/object/{obj['bucket']}/{obj['key']}",
                                       headers={"apikey": settings.supabase_secret_key,
                                                "Authorization": f"Bearer {settings.supabase_secret_key}"})
                res.raise_for_status()
                data, mime = res.content, res.headers["content-type"]
            if not data or not mime.startswith(("image/", "video/")):
                raise ValueError("Unexpected backup response")
            obj.update(size=len(data), sha256=digest(data), mime=mime)
            (folder / str(index)).write_bytes(data)

    limit = asyncio.Semaphore(5)
    async with httpx.AsyncClient(timeout=35) as client:
        await asyncio.gather(*(fetch(client, idx, obj) for idx, obj in enumerate(objects)))
    raw = json.dumps({"origin": settings.supabase_url, "account": settings.r2_account_id,
                      "rows": rows, "objects": objects}, sort_keys=True).encode()
    (folder / "manifest.json").write_bytes(raw)
    (folder / "manifest.sha256").write_text(digest(raw))
    verified(folder)
    print(f"Verified {len(rows)} works, {len(objects)} objects, {sum(o['size'] for o in objects)} bytes")
    print("Manifest SHA-256", digest(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        asyncio.run(backup(args.folder))
    except Exception as error:
        print("Backup incomplete. No cloud writes.", type(error).__name__,
              str(error) if type(error) is ValueError else "")
        raise SystemExit(1) from None
