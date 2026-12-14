"""Manual cutover only. Use a fresh verified backup, after pausing writes."""
import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from sqlalchemy import text

from scripts.backup_exhibition_media import SOURCES, digest, source_keys, verified
from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, R2_STAGING_BUCKET
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage


def target(bucket: str) -> str:
    return R2_STAGING_BUCKET if bucket == R2_PUBLISHED_BUCKET else "works-review"


def private_metadata(row: dict[str, Any]) -> Any:
    if row["media"] is None:
        return None
    path = row["path"] + (".poster.jpg" if row["mime"].startswith("video/") else "")
    return {**row["media"], "url": path, "sizes": [
        {"w": size["w"], "url": f"{path}.feed-{int(size['w'])}.webp"}
        for size in row["media"].get("sizes", [])
    ]}


async def object_check(client: httpx.AsyncClient, r2: Any, obj: dict[str, Any],
                       copy: bytes | None = None, *, public: bool = False) -> None:
    settings = get_settings()
    key = obj["key"]
    bucket = obj["bucket"] if public else target(obj["bucket"])
    if obj["bucket"] == R2_PUBLISHED_BUCKET:
        if not public:
            key = "exhibition-originals/" + key
        def read() -> bytes:
            from botocore.exceptions import ClientError  # type: ignore[import-untyped]
            try:
                res = r2.get_object(Bucket=bucket, Key=key)
            except ClientError as err:
                if copy is None or err.response["Error"]["Code"] != "NoSuchKey":
                    raise
                r2.put_object(Bucket=bucket, Key=key, Body=copy, ContentType=obj["mime"],
                              CacheControl="private, no-store", IfNoneMatch="*")
                res = r2.get_object(Bucket=bucket, Key=key)
            with res["Body"] as stream:
                return bytes(stream.read())
        data = await asyncio.to_thread(read)
    else:
        headers = {"apikey": settings.supabase_secret_key, "Authorization": f"Bearer {settings.supabase_secret_key}"}
        url = f"{settings.supabase_url}/storage/v1/object/{bucket}/{quote(key, safe='/')}"
        response = await client.get(url, headers=headers)
        if copy is not None and response.status_code in (400, 404):
            created = await client.post(url, headers={**headers, "Content-Type": obj["mime"],
                                        "cache-control": "private, no-store", "x-upsert": "false"}, content=copy)
            created.raise_for_status()
            response = await client.get(url, headers=headers)
        response.raise_for_status()
        data = response.content
    if digest(data) != obj["sha256"]:
        raise ValueError("Object checksum mismatch")


async def cutover(stage: str, folder: Path, expected: str) -> None:
    settings = get_settings()
    data = verified(folder)
    if (folder / "manifest.sha256").read_text() != expected or not data["rows"]:
        raise ValueError("Invalid backup confirmation")
    storage = R2VideoWorkStorage(settings)
    r2 = storage._client()
    if not settings.r2_media_base_url or not os.getenv("CLOUDFLARE_ZONE_ID") or not os.getenv("CF_MEDIA_PURGE_TOKEN"):
        raise ValueError("Configure R2 and Cloudflare cache purge access first")
    async with get_session_factory()() as db, httpx.AsyncClient(timeout=35) as client:
        private = await db.scalar(text("select not public from storage.buckets where id='works-review'"))
        if not private:
            raise ValueError("Private bucket missing or public")
        if stage in ("copy", "switch"):
            # Preflight both providers before copying a single object. Free plans fail here.
            await storage.purge_paths([o["key"] for o in data["objects"] if o["bucket"] == settings.works_bucket][:1])
            await storage.purge_video_paths([o["key"] for o in data["objects"] if o["bucket"] == R2_PUBLISHED_BUCKET][:1])
        if stage != "revoke":
            actual = (await db.execute(text(SOURCES), {"bucket": settings.works_bucket})).mappings()
            if [dict(item) for item in actual] != data["rows"]:
                raise ValueError("Inventory changed. Take another backup.")
        for row in data["rows"]:
            keys = await source_keys(db, r2, row["bucket"], row["path"])
            expected_keys = {obj["key"] for obj in data["objects"] if obj["id"] == row["id"]}
            if not keys <= expected_keys or (stage != "revoke" and keys != expected_keys):
                raise ValueError("Source file inventory changed. Stop and reconcile the backup.")
        for index, item in enumerate(data["objects"]):
            if stage != "revoke":
                await object_check(client, r2, item, public=True)
            payload = (folder / str(index)).read_bytes() if stage == "copy" else None
            await object_check(client, r2, item, payload)
        if stage == "switch":
            for row in data["rows"]:
                changed = await db.scalar(text("""
                    update public.works set storage_bucket=:dest, media=cast(:media as jsonb)
                    where work_id=cast(:id as uuid) and storage_path=:path and storage_bucket=:bucket
                    returning work_id
                """), {**row, "dest": target(row["bucket"]), "media": json.dumps(private_metadata(row))
                       if row["media"] else None})
                if not changed:
                    raise ValueError("Switch conflict")
            await db.commit()
        if stage == "revoke":
            for row in data["rows"]:
                ok = await db.scalar(text("""
                    select exists(select 1 from public.works where work_id=cast(:id as uuid)
                        and storage_bucket=:dest and storage_path=:path)
                """), {**row, "dest": target(row["bucket"])})
                if not ok:
                    raise ValueError("Switch incomplete")
            await db.rollback()
            await revoke(client, r2, storage, data["objects"])
    print(stage, "verified", len(data["objects"]))


async def revoke(client: httpx.AsyncClient, r2: Any, storage: R2VideoWorkStorage,
                 objects: list[dict[str, Any]]) -> None:
    settings = get_settings()
    supabase = [o["key"] for o in objects if o["bucket"] == settings.works_bucket]
    videos = [o["key"] for o in objects if o["bucket"] == R2_PUBLISHED_BUCKET]
    await storage.purge_paths(supabase[:1])  # prove entitlement before the first deletion
    await storage.purge_video_paths(videos)
    for obj in objects:
        if obj["bucket"] == R2_PUBLISHED_BUCKET:
            try:
                await object_check(client, r2, obj, public=True)
            except r2.exceptions.NoSuchKey:
                continue
            await asyncio.to_thread(r2.delete_object, Bucket=R2_PUBLISHED_BUCKET, Key=obj["key"])
        else:
            if await storage.photo_object_exists(obj["key"]):
                await object_check(client, r2, obj, public=True)
                await storage.delete_exact([obj["key"]])
    await storage.purge_paths(supabase)
    await storage.purge_video_paths(videos)
    await asyncio.sleep(65)
    for obj in objects:
        res = await client.get(storage.public_url(obj["key"]))
        if res.status_code not in (403, 404) and not (
            res.status_code == 400 and str(res.json().get("statusCode")) == "404"
        ):
            raise ValueError("Public access revocation unverified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["copy", "verify", "switch", "revoke"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--confirmed-purge-and-write-freeze", action="store_true", required=True)
    args = parser.parse_args()
    try:
        asyncio.run(cutover(args.stage, args.folder, args.sha256))
    except Exception as error:
        print("Stopped", type(error).__name__, str(error) if type(error) is ValueError else "")
        raise SystemExit(1) from None
