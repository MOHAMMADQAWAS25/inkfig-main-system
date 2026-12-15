from collections.abc import Iterable, Mapping
from typing import Any

from src.infrastructure.integrations.exhibition_watermark import (
    LEGACY_LOGO_PREVIEW_READY_VERSION, LOGO_RENDER_VERSION, PREVIEW_READY_VERSION, PREVIEW_WIDTHS, RENDER_VERSION,
)
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage


def exhibition_media_sql(work_id: str, exhibition_id: str | None = None) -> str:
    context = f"and es.exhibition_id={exhibition_id}" if exhibition_id else ""
    return f"""(
        select coalesce(case when em.ready and em.logo_path is not distinct from exhibition.logo_path
                             then case when em.render_version in ({PREVIEW_READY_VERSION}, {LEGACY_LOGO_PREVIEW_READY_VERSION}, {LOGO_RENDER_VERSION + PREVIEW_READY_VERSION - RENDER_VERSION})
                                       then em.object_prefix || '/previews' else em.object_prefix end end, '')
        from exhibition_submissions es
        join exhibitions exhibition on exhibition.exhibition_id=es.exhibition_id
        left join exhibition_media em on em.submission_id=es.submission_id
        where es.work_id={work_id} and es.status='approved' {context}
          and exhibition.event_at <= now()
          and not exists(select 1 from full_exhibition_blocks b
                         where b.exhibition_id=es.exhibition_id and b.user_id=es.user_id)
        order by case when em.ready and em.logo_path is not distinct from exhibition.logo_path
                      then 0 else 1 end, exhibition.event_at desc, exhibition.exhibition_id
        limit 1
    )"""


def public_media_sql(work_id: str) -> str:
    # A missing match is never permission to use the original.
    return f"""case when exists(select 1 from inkfig_internal.regular_work_ids regular
                                  where regular.work_id={work_id}) then '__regular__'
                    else {exhibition_media_sql(work_id)} end"""


def delivery_media(
    storage: SupabaseWorkStorage,
    path: str,
    prefix: str | None,
    media: Any = None,
) -> dict[str, Any]:
    if prefix == "__regular__":
        return {
            "image_url": storage.work_image_url(path),
            "video_url": storage.work_video_url(path),
            "media": media,
        }
    if not prefix or not isinstance(storage, R2VideoWorkStorage):
        return {"image_url": "data:,", "video_url": None, "media": None}
    extension = path.rsplit(".", 1)[-1]
    asset_prefix = prefix.removesuffix("/previews")
    image_url = storage.exhibition_media_url(f"{asset_prefix}/image.webp")
    sizes: list[dict[str, Any]] = []
    if media and asset_prefix != prefix:
        for target in PREVIEW_WIDTHS:
            width = min(media["width"], target)
            sizes.append({"w": width, "url": storage.exhibition_media_url(f"{prefix}/{target}.webp")})
            if width == media["width"]:
                break
    return {
        "image_url": image_url,
        "video_url": storage.exhibition_media_url(f"{asset_prefix}/video.{extension}")
        if extension in {"mp4", "webm"} else None,
        "media": {**media, "url": image_url, "sizes": sizes} if media else None,
    }


async def private_submission_media(storage: SupabaseWorkStorage, rows: Iterable[Mapping[Any, Any]]) -> dict[str, dict[str, Any]]:
    """Only called after submission owner/reviewer authorization. Never sign arbitrary JSON URLs."""
    from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, R2_STAGING_BUCKET, R2_VIDEO_PREFIX, poster_path

    private: dict[str, dict[str, Any]] = {}
    photos: dict[str, Any] = {}
    keys: set[str] = set()
    legacy_keys: set[str] = set()
    legacy = storage.legacy_review_bucket if isinstance(storage, R2VideoWorkStorage) else None
    for row in rows:
        path = row["storage_path"]
        if not path or row.get("media_removed"):
            continue
        media = row.get("media")
        if path.startswith(R2_VIDEO_PREFIX):
            if row.get("storage_bucket") == R2_STAGING_BUCKET and isinstance(storage, R2VideoWorkStorage):
                image = storage.original_url(poster_path(path))
                private[path] = {"image_url": image, "video_url": storage.original_url(path),
                                 "media": {**media, "url": image, "sizes": []} if media else None}
            elif legacy and row.get("storage_bucket") == R2_PUBLISHED_BUCKET and isinstance(storage, R2VideoWorkStorage):
                image = storage.legacy_video_preview(poster_path(path))
                private[path] = {"image_url": image, "video_url": storage.legacy_video_preview(path),
                                 "media": {**media, "url": image, "sizes": []} if media else None}
        elif row.get("storage_bucket") == "works-review" or (legacy and row.get("storage_bucket") == legacy):
            photos[path] = media
            group = keys if row.get("storage_bucket") == "works-review" else legacy_keys
            group.add(path)
            for size in (media or {}).get("sizes", []):
                group.add(f"{path}.feed-{int(size['w'])}.webp")
    if photos:
        urls = await storage.private_photos().sign_private_batch(sorted(keys)) if keys else {}
        if legacy_keys:
            urls.update(await storage.sign_private_batch(sorted(legacy_keys)))
        for path, media in photos.items():
            if path not in urls:
                continue
            sizes = [{"w": size["w"], "url": urls[key]} for size in (media or {}).get("sizes", [])
                     if (key := f"{path}.feed-{int(size['w'])}.webp") in urls]
            private[path] = {"image_url": urls[path], "video_url": None,
                             "media": {**media, "url": urls[path], "sizes": sizes} if media else None}
    return private
