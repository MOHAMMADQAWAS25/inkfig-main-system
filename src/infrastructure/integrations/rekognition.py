import asyncio
from functools import lru_cache
from io import BytesIO
from typing import Any

from PIL import Image, ImageOps

from src.entities.moderation import MIN_CONFIDENCE, REVIEW_LABELS
from src.infrastructure.integrations.work_media import ImageDecoder, MAX_DECODED_PIXELS, MAX_IMAGE_PIXELS


@lru_cache(maxsize=1)
def _client() -> Any:
    # First use only, never during Lambda initialization.
    import boto3  # type: ignore[import-not-found,import-untyped]
    from botocore.config import Config  # type: ignore[import-not-found,import-untyped]

    return boto3.client("rekognition", config=Config(
        connect_timeout=2, read_timeout=4, retries={"mode": "standard", "total_max_attempts": 2},
    ))


def _image_bytes(data: bytes) -> bytes:
    # Only the moderation copy is converted. Keep compatible originals and frame JPEGs intact.
    with Image.open(BytesIO(data)) as source:
        if source.width * source.height > MAX_IMAGE_PIXELS:
            raise ValueError("Unsupported moderation dimensions")
        if (source.format in {"JPEG", "PNG"} and len(data) <= 5_000_000
                and min(source.size) >= 80 and max(source.size) <= 10000
                and not getattr(source, "is_animated", False) and source.getexif().get(274, 1) == 1
                and source.mode == "RGB"):
            return data
        source.draft("RGB", (2048, 2048))
        if source.width * source.height > MAX_DECODED_PIXELS:
            raise ValueError("Unsupported moderation dimensions")
        image = ImageOps.exif_transpose(source)
        if image.mode in ("RGBA", "LA", "P") or "transparency" in image.info:
            rgba = image.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
        else:
            image = image.convert("RGB")
        image.thumbnail((10000, 10000), Image.Resampling.LANCZOS)
        if min(image.size) < 80:
            image = ImageOps.pad(image, (max(80, image.width), max(80, image.height)), color="white")
        for quality in (96, 88, 75, 70):
            output = BytesIO()
            image.save(output, format="JPEG", quality=quality)
            if output.tell() <= 5_000_000:
                return output.getvalue()
            if quality == 75:
                image.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
        raise ValueError("Moderation image exceeds byte limit")


def review_flags(response: dict[str, Any]) -> dict[str, float]:
    # Missing/malformed responses must fail publication, never be treated as clean.
    labels = response["ModerationLabels"]
    if not isinstance(labels, list):
        raise ValueError("Missing moderation labels")
    flags: dict[str, float] = {}
    for label in labels:
        score = label["Confidence"]
        name, parent = label["Name"], label.get("ParentName", "")
        if (type(score) not in (int, float) or not 0 <= score <= 100
                or not isinstance(name, str) or not name or not isinstance(parent, str)):
            raise ValueError("Invalid moderation label")
        if score >= MIN_CONFIDENCE and (name in REVIEW_LABELS or parent in REVIEW_LABELS):
            key = "rekognition:" + name
            flags[key] = max(flags.get(key, 0.0), score / 100)
    return flags


class RekognitionModerator:
    def __init__(self, decoder: ImageDecoder | None = None) -> None:
        self._decoder = decoder or ImageDecoder()

    async def review_flags(self, data: bytes) -> dict[str, float]:
        return await asyncio.to_thread(self._detect, data)

    def _detect(self, data: bytes) -> dict[str, float]:
        image = self._decoder.run(_image_bytes, data)
        response = _client().detect_moderation_labels(Image={"Bytes": image}, MinConfidence=MIN_CONFIDENCE)
        return review_flags(response)
