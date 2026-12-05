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
          and not exists(select 1 from exhibition_blocks b
                         where b.exhibition_id=es.exhibition_id and b.user_id=es.user_id)
        order by case when em.ready and em.logo_path is not distinct from exhibition.logo_path
                      then 0 else 1 end, exhibition.event_at desc, exhibition.exhibition_id
        limit 1
    )"""


def delivery_media(
    storage: SupabaseWorkStorage,
    path: str,
    prefix: str | None,
    media: Any = None,
) -> dict[str, Any]:
    if prefix is None or (prefix == "" and not isinstance(storage, R2VideoWorkStorage)):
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
