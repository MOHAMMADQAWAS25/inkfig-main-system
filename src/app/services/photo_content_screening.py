from typing import Protocol

from src.entities.moderation import ImageModerator


class PhotoContentProvider(Protocol):
    model_name: str

    async def embed_image_bytes(self, data: bytes) -> list[float]: ...


class PhotoContentScreening:
    def __init__(self, provider: PhotoContentProvider | None, moderator: ImageModerator) -> None:
        self._moderator = moderator
        self._provider = provider

    @property
    def model_name(self) -> str:
        assert self._provider is not None
        return self._provider.model_name

    async def scan(self, data: bytes) -> tuple[list[float], dict[str, float]]:
        provider = self._provider
        if provider is None:
            raise RuntimeError("Photo indexing requires a Voyage provider")
        # Avoid decoding high-resolution originals twice concurrently in Lambda.
        flags = await self._moderator.review_flags(data)
        return await provider.embed_image_bytes(data), flags
