"""Operator-only R2 transfer. No Supabase Storage writes. See docs/PRIVATE_MEDIA.md."""
import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import asyncpg  # type: ignore[import-untyped]
import httpx

from src.infrastructure.config.settings import get_settings
from src.infrastructure.integrations.r2_objects import Objects, PRIVATE, PUBLIC, PRIVATE_CACHE, PUBLIC_CACHE, checked

Record = dict[str, Any]
REQUIRED = "20261214_042_two_artwork_categories.sql"
SCHEMA = Path(__file__).with_name("043_private_exhibition_media.sql")
WORKS = """
select work_id::text as id, storage_path as path, storage_bucket as bucket, mime_type as mime,
       status, media, exists(select 1 from public.work_content_reviews r
           where r.work_id=w.work_id and r.scope='public' and r.status='pending') as pending_review,
       upload_exhibition_id is not null
       or exists(select 1 from exhibition_submissions s where s.work_id=w.work_id)
       or exists(select 1 from exhibition_submission_history h where h.work_id=w.work_id) as exhibition
from public.works w order by work_id
"""


def check(ok: object, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


async def records(db: Any) -> Record:
    works = [dict(row) for row in await db.fetch(WORKS)]
    for row in works:
        if isinstance(row["media"], str):
            row["media"] = json.loads(row["media"])
    return {
        "works": works,
        "avatars": [dict(row) for row in await db.fetch(
            "select user_id::text as id, avatar_object_path as path from user_profiles order by user_id")],
        "shows": [dict(row) for row in await db.fetch(
            "select exhibition_id::text as id, banner_path, logo_path, r2_banner_widths from exhibitions order by exhibition_id")],
        "renders": [dict(row) for row in await db.fetch(
            """select m.submission_id::text as id, m.object_prefix, m.ready, m.render_version,
                      w.mime_type as mime, (w.media->>'width')::integer as width
               from exhibition_media m join exhibition_submissions s using (submission_id)
               join works w on w.work_id=s.work_id order by m.submission_id""")],
    }


def destination(bucket: str, key: str, refs: Record, works_bucket: str) -> tuple[str, str]:
    checked(key)
    base = re.sub(r"[.]feed-[0-9]+[.]webp$", "", key)
    if bucket == PRIVATE:
        return PRIVATE, key
    if bucket == "profile-avatars" and any(a["path"] == key for a in refs["avatars"]):
        return PUBLIC, "avatars/" + key
    if bucket == "exhibition-banners" and any(base in (e["banner_path"], e["logo_path"]) for e in refs["shows"]):
        return PUBLIC, "exhibitions/" + key
    original = base.removesuffix(".poster.jpg")
    if bucket in (works_bucket, "works-review", PUBLIC):
        work = next((w for w in refs["works"] if w["path"] == original and w["bucket"] == bucket), None)
        if work:
            if bucket == PUBLIC:
                if work["exhibition"]:
                    return PRIVATE, "exhibition-originals/" + key
                if work["status"] == "published":
                    return PUBLIC, key
            elif bucket == "works-review" or work["exhibition"]:
                return PRIVATE, "private/images/" + key
            elif work["status"] == "published":
                return PUBLIC, "artworks/" + key
    # Unknown or unreferenced objects must never become public by inference.
    return PRIVATE, "retired/import/" + bucket + "/" + key


def validate_links(refs: Record, keys: set[tuple[str, str]]) -> None:
    for avatar in refs["avatars"]:
        if avatar["path"]:
            check(("profile-avatars", avatar["path"]) in keys, "Missing avatar")
    for show in refs["shows"]:
        for path in (show["banner_path"], show["logo_path"]):
            if path:
                check(("exhibition-banners", path) in keys, "Missing exhibition asset")
    for work in refs["works"]:
        if work.get("pending_review"):
            check(work["status"] == "draft" and not work["exhibition"], "Inconsistent pending moderation record")
            path = work["path"]
            bucket = PRIVATE if path.startswith("r2-video/") else "works-review"
            check(work["bucket"] == bucket, "Unexpected moderation storage")
            key = "content-review/" + path if bucket == PRIVATE else path
            check((bucket, key) in keys, "Missing moderation original")
            if work["mime"].startswith("video/"):
                check((bucket, key + ".poster.jpg") in keys, "Missing moderation poster")
        if work["status"] != "published":
            continue
        path, bucket = work["path"], work["bucket"]
        check((bucket, path) in keys, "Missing published source")
        if work["mime"].startswith("video/"):
            check(bucket == PUBLIC or not work["exhibition"], "Unexpected legacy exhibition video. Reconcile before switch.")
            path += ".poster.jpg"
            check((bucket, path) in keys, "Missing poster")
        for size in (work["media"] or {}).get("sizes", []):
            check((bucket, f"{path}.feed-{int(size['w'])}.webp") in keys, "Missing variant")
    for render in refs["renders"]:
        if render["ready"]:
            check((PRIVATE, "exhibition-media/" + render["object_prefix"] + "/image.webp") in keys,
                  "Missing watermark or poster")
            prefix = "exhibition-media/" + render["object_prefix"] + "/"
            if render["mime"].startswith("video/"):
                check((PRIVATE, prefix + "video." + render["mime"].split("/")[1]) in keys,
                      "Missing watermarked video")
            from src.infrastructure.integrations.exhibition_watermark import (
                LEGACY_LOGO_PREVIEW_READY_VERSION, LOGO_RENDER_VERSION, PREVIEW_READY_VERSION, PREVIEW_WIDTHS, RENDER_VERSION,
            )
            if render["width"] and render["render_version"] in (
                PREVIEW_READY_VERSION, LEGACY_LOGO_PREVIEW_READY_VERSION,
                LOGO_RENDER_VERSION + PREVIEW_READY_VERSION - RENDER_VERSION,
            ):
                for width in PREVIEW_WIDTHS:
                    check((PRIVATE, prefix + f"previews/{width}.webp") in keys, "Missing watermarked thumbnail")
                    if width >= render["width"]:
                        break


async def inventory(db: Any, store: Objects) -> dict[tuple[str, str], int]:
    out = {(b, k): int(n) for b, k, n in await db.fetch(
        "select bucket_id,name,metadata->>'size' from storage.objects")}
    check(all(b in (store.settings.works_bucket, "works-review", "profile-avatars", "exhibition-banners")
              for b, _ in out), "Unexpected Supabase bucket")
    for bucket in (PUBLIC, PRIVATE):
        for page in store.client.get_paginator("list_objects_v2").paginate(Bucket=bucket):
            for obj in page.get("Contents", []):
                out[bucket, obj["Key"]] = int(obj["Size"])
    return out


async def source(client: httpx.AsyncClient, store: Objects, bucket: str, key: str) -> tuple[bytes, str]:
    checked(key)
    if bucket in (PUBLIC, PRIVATE):
        obj = store.client.get_object(Bucket=bucket, Key=key)
        with obj["Body"] as stream:
            return stream.read(), obj.get("ContentType", "application/octet-stream")
    settings = store.settings
    url = settings.supabase_url.rstrip("/") + "/storage/v1/object/" + bucket + "/" + quote(key, safe="/")
    response = await client.get(url, headers={"apikey": settings.supabase_secret_key,
                                              "Authorization": "Bearer " + settings.supabase_secret_key})
    response.raise_for_status()
    return response.content, response.headers["content-type"].split(";")[0]


def identity(store: Objects) -> Record:
    s = store.settings
    return {"origin": s.supabase_url, "account": s.r2_account_id, "media": s.r2_media_base_url,
            "works_bucket": s.works_bucket}


async def backup(folder: Path, db: Any, store: Objects) -> None:
    check(Path(__file__).resolve().parents[1] not in folder.resolve().parents, "Backup inside repository")
    folder.mkdir(mode=0o700, exist_ok=False)
    refs = await records(db)
    keys = await inventory(db, store)
    check(keys and refs["works"], "Empty inventory")
    validate_links(refs, set(keys))
    files: list[Record] = []
    async with httpx.AsyncClient(timeout=60) as client:
        for (bucket, key), size in sorted(keys.items()):
            dest, target = destination(bucket, key, refs, store.settings.works_bucket)
            data, mime = await source(client, store, bucket, key)
            check(len(data) == size and size > 0, "Invalid source length")
            if dest == PUBLIC:
                check(mime in ("image/jpeg", "image/png", "image/webp", "image/avif", "video/mp4", "video/webm"),
                      "Unexpected public MIME type")
            (folder / str(len(files))).write_bytes(data)
            files.append(dict(bucket=bucket, key=key, size=size, mime=mime, dest=dest, target=target, sha=digest(data)))
    data = encoded(dict(identity=identity(store), refs=refs, files=files))
    (folder / "manifest.json").write_bytes(data)
    sha = digest(data)
    (folder / "manifest.sha256").write_text(sha)
    load_backup(folder, sha, store)
    print("Verified objects", len(files), "bytes", sum(o["size"] for o in files), "SHA256", sha)


def load_backup(folder: Path, sha: str, store: Objects) -> Record:
    raw = (folder / "manifest.json").read_bytes()
    check(digest(raw) == sha and (folder / "manifest.sha256").read_text().strip() == sha, "Manifest changed")
    data: Record = json.loads(raw)
    check(data["identity"] == identity(store) and data["files"], "Wrong environment or empty snapshot")
    for index, item in enumerate(data["files"]):
        payload = (folder / str(index)).read_bytes()
        check(len(payload) == item["size"] and digest(payload) == item["sha"], "Damaged backup")
        check(destination(item["bucket"], item["key"], data["refs"], store.settings.works_bucket)
              == (item["dest"], item["target"]), "Target mapping changed")
    return data


def private_metadata(row: Record) -> Any:
    if row["media"] is None:
        return None
    path = row["path"] + (".poster.jpg" if row["mime"].startswith("video/") else "")
    return {**row["media"], "url": path, "sizes": [
        {"w": size["w"], "url": f"{path}.feed-{int(size['w'])}.webp"}
        for size in row["media"].get("sizes", [])
    ]}


def switched(data: Record, store: Objects) -> Record:
    refs = json.loads(encoded(data["refs"]))
    for row in refs["works"]:
        if row["status"] != "published":
            continue
        if row["exhibition"]:
            row["bucket"] = PRIVATE if row["bucket"] == PUBLIC else "works-review"
            row["media"] = private_metadata(row)
        elif row["media"] and row["bucket"] == store.settings.works_bucket:
            media = private_metadata(row)
            for entry in [media, *media["sizes"]]:
                entry["url"] = store.url("artworks/" + entry["url"])
            row["media"] = media
    for show in refs["shows"]:
        path = show["banner_path"]
        if path:
            pattern = re.compile(re.escape(path) + r"[.]feed-([0-9]+)[.]webp")
            show["r2_banner_widths"] = sorted(int(m[1]) for item in data["files"]
                if item["bucket"] == "exhibition-banners" and (m := pattern.fullmatch(item["key"])))
    return refs

async def change_refs(db: Any, before: Record, after: Record) -> None:
    async with db.transaction():
        await db.execute("set local lock_timeout = '5s'")
        await db.execute("lock table works, exhibitions, exhibition_submissions, exhibition_submission_history, "
                         "exhibition_media, user_profiles, work_content_reviews in share row exclusive mode")
        check(await records(db) == before, "References changed. Keep the write freeze and reconcile.")
        for old, new in zip(before["works"], after["works"], strict=True):
            if old != new:
                await db.execute("update works set storage_bucket=$1, media=$2::jsonb where work_id=$3::text::uuid",
                                 new["bucket"], json.dumps(new["media"]) if new["media"] else None, new["id"])
        for old, new in zip(before["shows"], after["shows"], strict=True):
            if old != new:
                await db.execute("update exhibitions set r2_banner_widths=$1 where exhibition_id=$2::text::uuid",
                                 new["r2_banner_widths"], new["id"])
        check(await records(db) == after, "Reference verification failed")


def verify_target(store: Objects, item: Record, payload: bytes | None) -> None:
    bucket, key = item["dest"], item["target"]
    check(bucket in (PUBLIC, PRIVATE), "Unknown target")
    if payload is not None and not store.exists(bucket, key):
        check(digest(payload) == item["sha"], "Source changed")
        store.client.put_object(Bucket=bucket, Key=key, Body=payload, ContentType=item["mime"],
                                CacheControl=PUBLIC_CACHE if bucket == PUBLIC else PRIVATE_CACHE, IfNoneMatch="*")
    check(digest(store.read(bucket, key, item["size"])) == item["sha"], "Target hash mismatch")


async def verify(data: Record, folder: Path, store: Objects, db: Any, stage: str) -> None:
    retiring = stage == "retire-public-r2"
    expected = switched(data, store) if stage in ("rollback", "check-active", "check-rollback", "retire-public-r2") else data["refs"]
    check(await records(db) == expected, "References changed. Reconcile before proceeding.")
    keys = await inventory(db, store)
    sources = {(o["bucket"], o["key"]) for o in data["files"]}
    targets = {(o["dest"], o["target"]) for o in data["files"]}
    check(set(keys) <= sources | targets, "Uninventoried files")
    async with httpx.AsyncClient(timeout=60) as client:
        for index, item in enumerate(data["files"]):
            src = item["bucket"], item["key"]
            if retiring and src[0] == PUBLIC and item["dest"] == PRIVATE and src not in keys:
                pass  # A previous, interrupted retirement already removed this source.
            else:
                check(keys.get(src) == item["size"], "Source inventory changed")
                payload, _ = await source(client, store, *src)
                check(digest(payload) == item["sha"], "Source hash mismatch")
            if stage in ("rollback", "check-rollback"):
                continue  # Restoration depends on intact sources, even if a destination is damaged.
            if src != (item["dest"], item["target"]):
                verify_target(store, item, (folder / str(index)).read_bytes() if stage == "copy" else None)
    check(await records(db) == expected, "Database changed during verification")


async def retire(data: Record, store: Objects) -> None:
    # ONLY former R2 public sources. This program has no Supabase delete or update operation.
    items = [o for o in data["files"] if o["bucket"] == PUBLIC and o["dest"] == PRIVATE]
    keys = [o["key"] for o in items]
    check(all(k.startswith("r2-video/") for k in keys), "Unexpected public source. Stop.")
    await store.purge(keys)
    for item in items:
        key = item["key"]
        verify_target(store, item, None)
        if store.exists(PUBLIC, key):
            check(digest(store.read(PUBLIC, key, item["size"])) == item["sha"], "Source changed")
            store.delete(PUBLIC, key)
    await store.purge(keys)
    async with httpx.AsyncClient(timeout=20) as client:
        for key in keys:
            check(not store.exists(PUBLIC, key), "Public source remains")
            response = await client.get(store.url(key), headers={"Range":"bytes=0-0"})
            check(response.status_code in (403, 404), "Old R2 URL still available")


async def run(args: argparse.Namespace) -> None:
    settings = get_settings()
    db = await asyncpg.connect(settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1))
    try:
        stage = args.stage
        if stage == "schema":
            check(args.freeze, "Confirm the write freeze")
            async with db.transaction():
                check(await db.fetchval("select exists(select 1 from schema_migrations where filename=$1)", REQUIRED),
                      "Apply the approved category migrations through 042 first")
                await db.execute(SCHEMA.read_text(encoding="utf8"))
                await db.execute("insert into schema_migrations(filename) values($1) on conflict do nothing", SCHEMA.name)
            print("Visibility and banner schema ready. Storage mode unchanged.")
            return
        check(await db.fetchval("select exists(select 1 from schema_migrations where filename=$1)", SCHEMA.name),
              "Apply manual schema 043 before this backend release")
        if stage == "check-schema":
            print("Schema verified")
            return
        check(args.freeze and args.folder, "Protected snapshot path and write freeze required")
        store = Objects(settings)
        if stage == "backup":
            await backup(args.folder, db, store)
            return
        data = load_backup(args.folder, args.sha256, store)
        if stage == "check-backup":
            print("Local backup verified", len(data["files"]))
            return
        await verify(data, args.folder, store, db, stage)
        if stage == "prepare":
            await change_refs(db, data["refs"], switched(data, store))
        elif stage == "rollback":
            await change_refs(db, switched(data, store), data["refs"])
        elif stage == "retire-public-r2":
            check(args.confirm_retire_public_r2 and settings.media_storage_mode == "r2",
                  "Confirm irreversible R2 retirement after testing both active stacks")
            from scripts.storage_mode import require_active_stacks
            require_active_stacks(args.account, args.region)
            await retire(data, store)
        print(stage, "verified", len(data["files"]))
    finally:
        await db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["schema","check-schema","backup","check-backup","copy","verify",
                                         "prepare","check-active","rollback","retire-public-r2"])
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--sha256")
    parser.add_argument("--account")
    parser.add_argument("--region", default="eu-west-1")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--confirm-retire-public-r2", action="store_true")
    try:
        asyncio.run(run(parser.parse_args()))
    except Exception as error:
        print("Stopped", type(error).__name__, str(error) if type(error) is ValueError else "")
        raise SystemExit(1) from None
