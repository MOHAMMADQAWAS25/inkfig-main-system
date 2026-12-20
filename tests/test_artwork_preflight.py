import asyncio
from io import BytesIO
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from PIL import Image

from src.app.services.media_jobs import PublicationJobs
from src.app.services.photo_content_screening import PhotoContentScreening
from src.entities.exceptions.works import WorkImageTooLargeError
from src.entities.media_jobs import MediaJob
from src.infrastructure.integrations.work_media import validate_artwork_header


def png_header(width: int, height: int) -> bytes:
    import struct
    import zlib

    def chunk(name: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", b"") + chunk(b"IEND", b"")


def test_exact_limit_only_inspects_header() -> None:
    validate_artwork_header(png_header(5000, 5000))
    with pytest.raises(WorkImageTooLargeError):
        validate_artwork_header(png_header(5000, 5001))
    with BytesIO() as stream:
        Image.new("RGB", (200, 300)).save(stream, "JPEG")
        validate_artwork_header(stream.getvalue())


@pytest.mark.parametrize("data", [png_header(4800, 8534), b"not an image"])
def test_permanent_error_before_decoding_or_external_calls(data: bytes) -> None:
    store, provider, moderator, processor = AsyncMock(), AsyncMock(), AsyncMock(), AsyncMock()
    key = uuid4()
    store.claim.return_value = MediaJob(uuid4(), key, "image", "processing", uuid4())
    screen = PhotoContentScreening(provider, moderator, validate_artwork_header)

    async def publish(*args: object) -> None:
        await screen.scan(data, processor)

    Image.init()  # Load plugins before trapping artwork pixel access.
    with patch.object(Image.Image, "load", side_effect=AssertionError("pixel decode")):
        asyncio.run(PublicationJobs(store, AsyncMock()).process(key, "image", 1, publish))
    assert store.finish.await_args.args[:3] == (key, "failed", 422)
    if data.startswith(b"\x89PNG"):
        assert "25 megapixels" in store.finish.await_args.args[3]
    moderator.review_flags.assert_not_called()
    provider.embed_image_bytes.assert_not_called()
    processor.render.assert_not_called()
