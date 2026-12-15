"""Send only cleaned image bytes. No metadata, file names or private URLs."""
import asyncio
import base64
import io
from typing import Any
from urllib.parse import urlsplit

import httpx
from PIL import Image, ImageOps

from src.entities.dto.exhibitions import WebSource
from src.infrastructure.integrations.work_media import MAX_DECODED_PIXELS, MAX_IMAGE_PIXELS


def _key() -> str:
    import boto3  # type: ignore[import-untyped]
    from botocore.config import Config  # type: ignore[import-untyped]

    ssm = boto3.client("ssm", config=Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 1}))
    return str(ssm.get_parameter(Name="/inkfig/main/google-vision-api-key",
                                 WithDecryption=True)["Parameter"]["Value"])


def _payload(data: bytes) -> str:
    with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP", "GIF"]) as photo:
        if photo.width * photo.height > MAX_IMAGE_PIXELS:
            raise ValueError("Image too large")
        photo.draft("RGB", (1600, 1600))
        if photo.width * photo.height > MAX_DECODED_PIXELS:
            raise ValueError("Decoded image too large")
        photo.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        pixels = ImageOps.exif_transpose(photo).convert("RGBA")
        plain = Image.new("RGB", pixels.size, "white")
        plain.paste(pixels, mask=pixels.getchannel("A"))
        output = io.BytesIO()
        plain.save(output, "JPEG", quality=90)
    return base64.b64encode(output.getvalue()).decode("ascii")


def _external(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) > 2048 or "\\" in value or any(ord(c) <= 32 for c in value):
        return None
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").rstrip(".").lower()
        if (parts.scheme not in ("http", "https") or parts.username is not None
                or "." not in host or parts.port == 0 or host.endswith(".r2.cloudflarestorage.com")
                or host == "inkfig-hu.com" or host.endswith(".inkfig-hu.com")):
            return None
        return value
    except ValueError:
        return None


def sources(web: dict[str, Any]) -> list[WebSource]:
    # Ignore visual similarity, entity labels and deprecated scores.
    found: dict[str, WebSource] = {}
    seen_images: set[str] = set()
    for field in ("fullMatchingImages", "partialMatchingImages"):
        for page in web.get("pagesWithMatchingImages", []):
            url = _external(page.get("url"))
            if not url or not page.get(field):
                continue
            image = next((valid for item in page[field] if (valid := _external(item.get("url")))), None)
            if image:
                seen_images.add(image)
            found.setdefault(url, WebSource(kind="full" if field == "fullMatchingImages" else "partial",
                                           url=url, image_url=image))
        for item in web.get(field, []):
            url = _external(item.get("url"))
            if url and url not in seen_images:
                found.setdefault(url, WebSource(kind="full" if field == "fullMatchingImages" else "partial",
                                               url=url))
    return list(found.values())[:5]


async def detect(data: bytes) -> list[WebSource]:
    content = await asyncio.to_thread(_payload, data)
    key = await asyncio.to_thread(_key)
    async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
        response = await client.post(
            "https://vision.googleapis.com/v1/images:annotate",
            headers={"x-goog-api-key": key},
            json={"requests": [{"image": {"content": content},
                                "features": [{"type": "WEB_DETECTION", "maxResults": 10}]}]},
        )
        response.raise_for_status()
        result = response.json()["responses"][0]
    if "error" in result or not isinstance(result.get("webDetection"), dict):
        raise ValueError("Web check unavailable")
    return sources(result["webDetection"])
