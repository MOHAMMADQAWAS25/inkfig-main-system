import asyncio
import math
from collections.abc import Sequence
from typing import Protocol

CAPTIONS = {
    "explicit_sexual_activity": "A photo or illustration in which people are visibly engaged in a sexual act.",
    "sexualized_nudity": "A nude adult posed suggestively with emphasis on intimate body parts.",
    "suggestive_intimacy": "People embracing in a sexually suggestive pose.",
    "suggestive_posing": "A person posing suggestively in lingerie or underwear.",
    "ordinary_affection": "Two people cuddling, smiling, or hugging.",
    "swimwear": "A person or group posing in bikinis or swimsuits for a fashion photo.",
    "artistic_nudity": "A nude figure posing for a painting, sculpture, or figure study.",
    "traditional_clothing": "A person wearing a sari or other draped traditional clothing, with the waist or shoulders visible.",
    "athletic_clothing": "A person posing in a sleeveless athletic top and shorts.",
}
THRESHOLD = 0.42
_caption_cache: dict[str, list[list[float]]] = {}


class PhotoContentProvider(Protocol):
    model_name: str

    async def embed_image_bytes(self, data: bytes) -> list[float]: ...
    async def embed_tag_queries(self, queries: list[str]) -> list[list[float]]: ...


def flagged_captions(vector: Sequence[float], prompts: list[list[float]]) -> dict[str, float]:
    length = math.hypot(*vector)
    if not length or not math.isfinite(length):
        raise ValueError("Invalid image embedding")
    result = {}
    for key, prompt in zip(CAPTIONS, prompts, strict=True):
        denominator = length * math.hypot(*prompt)
        if not denominator or not math.isfinite(denominator):
            raise ValueError("Invalid caption embedding")
        score = math.fsum(a * b for a, b in zip(vector, prompt, strict=True)) / denominator
        if score >= THRESHOLD:
            result[key] = min(score, 1.0)
    return result


class PhotoContentScreening:
    def __init__(self, provider: PhotoContentProvider | None) -> None:
        self._provider = provider

    @property
    def model_name(self) -> str:
        assert self._provider is not None
        return self._provider.model_name

    async def _captions(self, provider: PhotoContentProvider) -> list[list[float]]:
        vectors = _caption_cache.get(provider.model_name)
        if vectors is None:
            vectors = await provider.embed_tag_queries(list(CAPTIONS.values()))
            if len(vectors) != len(CAPTIONS):
                raise ValueError("Missing caption embeddings")
            _caption_cache[provider.model_name] = vectors
        return vectors

    async def caption_embeddings(self) -> list[list[float]]:
        provider = self._provider
        if provider is None:
            raise RuntimeError("Content screening requires Voyage.")
        return await self._captions(provider)

    async def scan(self, data: bytes) -> tuple[list[float], dict[str, float]]:
        provider = self._provider
        if provider is None:
            raise RuntimeError("Photo content screening requires a Voyage provider")
        image, captions = await asyncio.gather(provider.embed_image_bytes(data), self._captions(provider))
        return image, flagged_captions(image, captions)
