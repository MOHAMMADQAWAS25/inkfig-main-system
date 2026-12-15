from io import BytesIO
from uuid import UUID, uuid4

import pytest
from PIL import Image

from src.app.services.work_service import WorkService
from src.entities.exceptions.works import UnsupportedWorkFileError, WorkImageTooSmallError
from src.entities.work_image_rules import validate_work_image_dimensions
from src.infrastructure.integrations.work_media import (
    ArtworkMediaProcessor,
    render_image,
)
from tests.test_work_service import FakeWorkRepository, FakeWorkStorage


def png(width: int, height: int) -> bytes:
    output = BytesIO()
    Image.new("RGB", (width, height), "#ff0000").save(output, "PNG")
    return output.getvalue()


def test_dimensions_color_and_variants_preserve_proportions() -> None:
    width, height, color, variants = render_image(png(1200, 600))
    assert (width, height, color) == (1200, 600, "#ff0000")
    assert [w for w, _ in variants] == [236, 474, 736, 1080]
    for w, content in variants:
        with Image.open(BytesIO(content)) as image:
            assert image.size == (w, w // 2)
            assert image.format == "WEBP"


def test_small_image_is_never_upscaled() -> None:
    assert [w for w, _ in render_image(png(100, 50))[3]] == [100]


def test_large_jpeg_uses_decoder_subsampling_without_changing_original_dimensions() -> (
    None
):
    output = BytesIO()
    with Image.new("RGB", (7000, 4667), "red") as image:
        image.save(output, "JPEG")
    width, height, _, variants = render_image(output.getvalue())
    assert (width, height) == (7000, 4667)
    assert [w for w, _ in variants] == [236, 474, 736, 1080]


def test_exif_rotation_reports_display_dimensions() -> None:
    output = BytesIO()
    image = Image.new("RGB", (800, 400), "red")
    exif = image.getexif()
    exif[274] = 6
    image.save(output, "JPEG", exif=exif)
    width, height, _, variants = render_image(output.getvalue())
    assert (width, height) == (400, 800)
    with Image.open(BytesIO(variants[0][1])) as resized:
        assert resized.height == resized.width * 2


def test_animation_uses_original_not_static_variants() -> None:
    output = BytesIO()
    first = Image.new("RGB", (40, 60), "red")
    first.save(
        output,
        "GIF",
        save_all=True,
        append_images=[Image.new("RGB", (40, 60), "blue")],
        duration=100,
        loop=0,
    )
    width, height, _, variants = render_image(output.getvalue())
    assert (width, height, variants) == (40, 60, [])


def test_invalid_and_oversized_images_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(UnsupportedWorkFileError):
        render_image(b"not an image")
    monkeypatch.setattr(
        "src.infrastructure.integrations.work_media.MAX_IMAGE_PIXELS", 100
    )
    with pytest.raises(UnsupportedWorkFileError):
        render_image(png(11, 10))


@pytest.mark.asyncio
async def test_publication_prepares_and_persists_media_first() -> None:
    class Storage(FakeWorkStorage):
        def __init__(self) -> None:
            super().__init__()
            self.uploaded: list[str] = []

        async def download_image(self, path: str) -> bytes:
            return png(200, 300)

        async def upload_variant(self, path: str, data: bytes) -> None:
            self.uploaded.append(path)

    repository, storage = FakeWorkRepository(), Storage()
    repository.path = "owner/art.png"
    service = WorkService(
        repository, storage, "works", media_processor=ArtworkMediaProcessor(storage, validate_work_image_dimensions)
    )
    await service.publish(uuid4(), uuid4())
    assert repository.published
    assert repository.media.width == 200
    assert storage.uploaded == ["owner/art.png.feed-200.webp"]


@pytest.mark.parametrize("width,height", [(200, 300), (201, 301), (500, 300), (200, 600)])
def test_artwork_minimum_includes_boundary(width: int, height: int) -> None:
    assert render_image(png(width, height), validate_work_image_dimensions)[:2] == (width, height)


@pytest.mark.parametrize("width,height", [(199, 300), (200, 299), (300, 200), (1, 1), (1000, 299)])
def test_artwork_rejects_either_dimension_below_minimum(width: int, height: int) -> None:
    with pytest.raises(WorkImageTooSmallError):
        render_image(png(width, height), validate_work_image_dimensions)


def test_artwork_minimum_uses_exif_display_orientation() -> None:
    for size, accepted in [((300, 200), True), ((200, 300), False)]:
        output = BytesIO()
        image = Image.new("RGB", size, "red")
        exif = image.getexif(); exif[274] = 6
        image.save(output, "JPEG", exif=exif)
        if accepted:
            assert render_image(output.getvalue(), validate_work_image_dimensions)[:2] == (200, 300)
        else:
            with pytest.raises(WorkImageTooSmallError):
                render_image(output.getvalue(), validate_work_image_dimensions)


@pytest.mark.asyncio
async def test_small_artwork_is_not_published_or_saved_and_uploads_no_variants() -> None:
    class Storage(FakeWorkStorage):
        async def download_image(self, path: str) -> bytes:
            return png(199, 300)

        async def upload_variant(self, path: str, data: bytes) -> None:
            pytest.fail("Rejected artwork must not upload variants")

    repository, storage = FakeWorkRepository(), Storage()
    repository.path = "owner/small.png"
    service = WorkService(repository, storage, "works", media_processor=ArtworkMediaProcessor(storage, validate_work_image_dimensions))
    with pytest.raises(WorkImageTooSmallError):
        await service.publish(uuid4(), uuid4())
    assert not repository.published
    assert not hasattr(repository, "media")


@pytest.mark.asyncio
async def test_publish_maps_small_image_to_422() -> None:
    from fastapi import HTTPException
    from src.interface.api.routes.works import publish

    class RejectingService(WorkService):
        async def publish(self, work_id: UUID, user_id: UUID) -> None:
            raise WorkImageTooSmallError

    service = RejectingService(FakeWorkRepository(), FakeWorkStorage(), "works")
    with pytest.raises(HTTPException) as error:
        await publish(uuid4(), service, uuid4(), None)
    assert error.value.status_code == 422
    assert "200 pixels wide and 300 pixels tall" in error.value.detail
