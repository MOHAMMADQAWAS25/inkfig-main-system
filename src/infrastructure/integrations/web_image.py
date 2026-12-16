"""Send only cleaned image bytes. No metadata, file names or private URLs."""
import io
from typing import Any
from urllib.parse import urlsplit

from PIL import Image, ImageOps

from src.infrastructure.integrations.work_media import MAX_DECODED_PIXELS, MAX_IMAGE_PIXELS


def parameter(name: str) -> str:
    import boto3  # type: ignore[import-untyped]
    from botocore.config import Config  # type: ignore[import-untyped]

    ssm = boto3.client("ssm", config=Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 1}))
    return str(ssm.get_parameter(Name=name,
                                 WithDecryption=True)["Parameter"]["Value"])


def clean_jpeg(data: bytes) -> bytes:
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
    return output.getvalue()


def external(value: Any) -> str | None:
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
