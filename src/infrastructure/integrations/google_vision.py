"""Send only cleaned image bytes. No metadata, file names or private URLs."""
import asyncio
import base64
from typing import Any

import httpx

from src.entities.dto.exhibitions import WebSource
from src.infrastructure.integrations.web_image import clean_jpeg, external, parameter


def _key() -> str:
    return parameter("/inkfig/main/google-vision-api-key")


def _payload(data: bytes) -> str:
    return base64.b64encode(clean_jpeg(data)).decode("ascii")


def sources(web: dict[str, Any]) -> list[WebSource]:
    # Ignore visual similarity, entity labels and deprecated scores.
    found: dict[str, WebSource] = {}
    seen_images: set[str] = set()
    for field in ("fullMatchingImages", "partialMatchingImages"):
        for page in web.get("pagesWithMatchingImages", []):
            url = external(page.get("url"))
            if not url or not page.get(field):
                continue
            image = next((valid for item in page[field] if (valid := external(item.get("url")))), None)
            if image:
                seen_images.add(image)
            found.setdefault(url, WebSource(kind="full" if field == "fullMatchingImages" else "partial",
                                           url=url, image_url=image))
        for item in web.get(field, []):
            url = external(item.get("url"))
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
