import asyncio
import base64
from io import BytesIO
import json
import math
from functools import lru_cache
from threading import Lock
from typing import Any

import httpx
from PIL import Image, ImageOps

from src.infrastructure.integrations.work_media import ImageDecoder


@lru_cache(maxsize=4)
def _secret_value(secret_id: str) -> str:
    import boto3  # type: ignore[import-not-found,import-untyped]

    response = boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)
    raw = str(response.get("SecretString", ""))
    if not raw:
        raise RuntimeError("The Voyage secret is empty.")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return raw
    if isinstance(value, dict) and value.get("VOYAGE_API_KEY"):
        return str(value["VOYAGE_API_KEY"])
    raise RuntimeError("The Voyage secret does not contain VOYAGE_API_KEY.")


class VoyageMultimodalEmbeddingClient:
    endpoint = "https://api.voyageai.com/v1/multimodalembeddings"
    max_embedding_pixels = 2_000_000
    max_source_pixels = 100_000_000
    max_video_bytes = 6 * 1024 * 1024

    def __init__(
        self,
        api_key: str,
        secret_id: str,
        model_name: str,
        dimension: int,
        decoder: ImageDecoder | None = None,
    ) -> None:
        self._api_key = api_key
        self._secret_id = secret_id
        self.model_name = model_name
        self._dimension = dimension
        self._decoder = decoder or ImageDecoder()
        self._key_lock = Lock()

    def _key(self) -> str:
        if self._api_key:
            return self._api_key
        if self._secret_id:
            # A clip and its frame batch can reach the cold secret cache together.
            with self._key_lock:
                return _secret_value(self._secret_id)
        raise RuntimeError("Voyage is not configured.")

    async def embed_query(self, query: str) -> list[float]:
        return await self._embed(
            [{"type": "text", "text": query}], input_type="query"
        )

    async def embed_tag_queries(self, queries: list[str]) -> list[list[float]]:
        return await self._embed_batch(
            [[{"type": "text", "text": query}] for query in queries],
            input_type="query",
        )

    async def embed_image(self, image_url: str) -> list[float]:
        return await self._embed_image_url(await self._prepare_image(image_url))

    async def embed_image_bytes(self, data: bytes) -> list[float]:
        encoded = await asyncio.to_thread(self._decoder.run, self._encode_image, data)
        return await self._embed_image_url(encoded)

    async def _prepare_image(self, image_url: str) -> str:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            response = await client.get(image_url)
        response.raise_for_status()
        return await asyncio.to_thread(self._encode_image, response.content)

    async def _embed_image_url(self, image_data_url: str) -> list[float]:
        return await self._embed(
            [{"type": "image_base64", "image_base64": image_data_url}],
            input_type="document",
        )

    async def embed_frame_images(self, frames: list[bytes]) -> list[list[float]]:
        contents = [
            [{"type": "image_base64", "image_base64": "data:image/jpeg;base64,"
              + base64.b64encode(frame).decode("ascii")}]
            for frame in frames
        ]
        return await self._embed_batch(contents, input_type="document")

    async def embed_video(self, validated_mp4: bytes) -> list[float]:
        """Embed MP4 bytes after the publishing pipeline validates the video."""
        if self.model_name != "voyage-multimodal-3.5":
            raise ValueError("Video indexing requires voyage-multimodal-3.5.")
        if not 0 < len(validated_mp4) <= self.max_video_bytes:
            raise ValueError("Video must be nonempty and no larger than 6 MiB.")

        encoded = base64.b64encode(validated_mp4).decode("ascii")
        return await self._embed(
            [{"type": "video_base64", "video_base64": f"data:video/mp4;base64,{encoded}"}],
            input_type="document",
        )

    def _encode_image(self, data: bytes) -> str:
        with Image.open(BytesIO(data)) as source:
            source.seek(0)
            image = ImageOps.exif_transpose(source)
            width, height = image.size
            pixels = width * height
            if pixels <= 0 or pixels > self.max_source_pixels:
                raise RuntimeError("Artwork image dimensions are unsafe to process.")
            if pixels > self.max_embedding_pixels:
                scale = math.sqrt(self.max_embedding_pixels / pixels)
                image = image.resize(
                    (max(1, int(width * scale)), max(1, int(height * scale))),
                    Image.Resampling.LANCZOS,
                )
            if image.mode != "RGB":
                if "A" in image.getbands():
                    background = Image.new("RGB", image.size, "white")
                    background.paste(image, mask=image.getchannel("A"))
                    image = background
                else:
                    image = image.convert("RGB")
            output = BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{encoded}"

    async def _embed(
        self, content: list[dict[str, str]], input_type: str
    ) -> list[float]:
        return (await self._embed_batch([content], input_type))[0]

    async def _embed_batch(
        self, contents: list[list[dict[str, str]]], input_type: str
    ) -> list[list[float]]:
        payload: dict[str, Any] = {
            "inputs": [{"content": content} for content in contents],
            "model": self.model_name,
            "input_type": input_type,
            "truncation": False,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                self.endpoint,
                headers={
                    "Authorization": f"Bearer {self._api_key or await asyncio.to_thread(self._key)}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
        response.raise_for_status()
        entries = response.json().get("data", [])
        if not isinstance(entries, list) or len(entries) != len(contents):
            raise RuntimeError("Voyage returned an unexpected embedding count.")
        vectors: dict[int, list[float]] = {}
        for position, entry in enumerate(entries):
            index = entry.get("index", position)
            embedding = entry.get("embedding")
            if (
                not isinstance(index, int) or index not in range(len(contents))
                or index in vectors or not isinstance(embedding, list)
                or len(embedding) != self._dimension
            ):
                raise RuntimeError("Voyage returned an invalid embedding.")
            vector = [float(value) for value in embedding]
            if not all(math.isfinite(value) for value in vector):
                raise RuntimeError("Voyage returned a non-finite embedding.")
            vectors[index] = vector
        return [vectors[index] for index in range(len(contents))]
