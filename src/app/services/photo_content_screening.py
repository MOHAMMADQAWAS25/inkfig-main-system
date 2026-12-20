import asyncio
from collections.abc import Callable
from typing import Protocol

from src.app.services.media_processing import timed
from src.entities.dto.media import RenderedImage
from src.entities.moderation import ImageModerator
from src.entities.repositories.works import WorkMediaProcessor


class PhotoContentProvider(Protocol):
    model_name: str

    async def embed_image_bytes(self, data: bytes) -> list[float]: ...


class PhotoContentScreening:
    def __init__(self, provider: PhotoContentProvider | None, moderator: ImageModerator,
                 validate_header: Callable[[bytes], None] | None = None) -> None:
        self._moderator = moderator
        self._provider = provider
        self._validate_header = validate_header

    @property
    def model_name(self) -> str:
        assert self._provider is not None
        return self._provider.model_name

    async def scan(
        self, data: bytes, processor: WorkMediaProcessor | None = None,
    ) -> tuple[list[float], dict[str, float], RenderedImage | None]:
        if self._validate_header is not None:
            await asyncio.to_thread(self._validate_header, data)
        provider = self._provider
        if provider is None:
            raise RuntimeError("Photo indexing requires a Voyage provider")
        # Queue the two network inputs before the more expensive WebP render.
        # All three share a decode lock. Rendering creates no storage objects.
        flags = asyncio.create_task(timed("photo.moderation", self._moderator.review_flags(data)))
        vector = asyncio.create_task(timed("photo.embedding", provider.embed_image_bytes(data)))
        if processor is None:
            await asyncio.gather(flags, vector, return_exceptions=True)
            return vector.result(), flags.result(), None
        image = asyncio.create_task(timed("photo.resize", processor.render(data)))
        await asyncio.gather(flags, vector, image, return_exceptions=True)
        rendered = image.result()  # Preserve the validation error on an invalid file.
        return vector.result(), flags.result(), rendered
