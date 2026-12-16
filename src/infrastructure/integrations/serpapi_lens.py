"""Image worker only. Send a sanitized copy, never a signed media URL."""
import asyncio
from typing import Any
from urllib.parse import urlsplit

import httpx

from src.entities.dto.exhibitions import WebSource
from src.infrastructure.integrations.web_image import clean_jpeg, external, parameter


def sources(data: dict[str, Any]) -> list[WebSource]:
    error = str(data.get("error", "")).lower()
    if any(message in error for message in (
        "hasn't returned any results", "has not returned any results", "did not return any results",
        "hasn't returned any matches", "has not returned any matches",
    )) or error.rstrip(".") == "no results":
        return []
    entries = data.get("exact_matches")
    if error or data.get("search_metadata", {}).get("status") != "Success" or not isinstance(entries, list):
        raise ValueError("Lens search unavailable")
    found: dict[str, WebSource] = {}
    for item in entries:
        url = external(item.get("link")) if isinstance(item, dict) else None
        if not url:
            continue
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".").lower()
        if host == "serpapi.com" or host.endswith(".serpapi.com"):
            continue
        page = parts._replace(fragment="").geturl()
        found.setdefault(page, WebSource(kind="full", url=page))
        if len(found) == 5:
            break
    return list(found.values())


async def _send(transport: httpx.AsyncBaseTransport, request: httpx.Request) -> dict[str, Any]:
    # The search endpoint requires a query credential. Use the transport directly
    # so HTTP client INFO logs never contain the URL and redirects aren't followed.
    request.extensions["timeout"] = httpx.Timeout(23, connect=3).as_dict()
    response = await transport.handle_async_request(request)
    try:
        if response.status_code != 200:
            raise ValueError("Lens service unavailable")
        await response.aread()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("Unexpected Lens response")
        return data
    finally:
        await response.aclose()


async def detect(data: bytes) -> list[WebSource]:
    async with asyncio.timeout(28):
        key = await asyncio.to_thread(parameter, "/inkfig/main/serpapi-api-key")
        jpeg = await asyncio.to_thread(clean_jpeg, data)
        async with httpx.AsyncHTTPTransport() as transport:
            upload = await _send(transport, httpx.Request(
                "POST", "https://serpapi.com/image", data={"api_key": key},
                files={"image": ("art.jpg", jpeg, "image/jpeg")},
            ))
            image_id = upload.get("image_id")
            if not isinstance(image_id, str) or not image_id or upload.get("error"):
                raise ValueError("Lens upload unavailable")
            result = await _send(transport, httpx.Request(
                "GET", "https://serpapi.com/search.json",
                params={"engine": "google_lens", "type": "exact_matches", "image_id": image_id,
                        "hl": "en", "api_key": key},
            ))
    return sources(result)
