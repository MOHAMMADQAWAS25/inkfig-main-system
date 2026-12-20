import asyncio
import warnings
from collections.abc import Callable
from io import BytesIO
from threading import Lock
from typing import ParamSpec, TypeVar

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from src.entities.dto.media import ImageMedia, ImageSize, RenderedImage
from src.entities.exceptions.works import StorageUploadError, UnsupportedWorkFileError, WorkImageTooLargeError
from src.entities.repositories.works import WorkStorage

VARIANT_WIDTHS = (236, 474, 736, 1080)
MAX_IMAGE_PIXELS = 80_000_000
MAX_DECODED_PIXELS = 25_000_000


def validate_artwork_header(data: bytes) -> None:
    """Check before EXIF access, which can cause Pillow to decode a full PNG."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP", "GIF"]) as image:
                if image.width * image.height > MAX_DECODED_PIXELS:
                    raise WorkImageTooLargeError
    except (Image.DecompressionBombWarning, Image.DecompressionBombError) as error:
        raise WorkImageTooLargeError from error
    except (OSError, ValueError, SyntaxError, EOFError) as error:
        raise UnsupportedWorkFileError from error

P = ParamSpec("P")
T = TypeVar("T")


class ImageDecoder:
    """One large PIL canvas operation at a time per upload, even on cancellation."""
    def __init__(self) -> None:
        self._lock = Lock()

    def run(self, decode: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
        with self._lock:
            return decode(*args, **kwargs)


def review_thumbnail(data: bytes) -> bytes:
    """Generate one bounded, metadata-free preview without writing an object."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP", "GIF"]) as original:
                if original.width * original.height > MAX_IMAGE_PIXELS:
                    raise UnsupportedWorkFileError
                original.draft("RGB", (192, 192))
                if original.width * original.height > MAX_DECODED_PIXELS:
                    raise UnsupportedWorkFileError
                original.thumbnail((192, 192), Image.Resampling.LANCZOS)
                image = ImageOps.exif_transpose(original).convert("RGBA")
                image.info.clear()
                output = BytesIO()
                image.save(output, "WEBP", quality=80)
                return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise UnsupportedWorkFileError from error


def render_image(
    data: bytes, validate_dimensions: Callable[[int, int], None] | None = None
) -> tuple[int, int, str, list[tuple[int, bytes]]]:
    """Decode once off the event loop; preserve animation through the original URL."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as original:
                if original.format not in {"JPEG", "PNG", "WEBP", "GIF"}:
                    raise UnsupportedWorkFileError
                if original.width * original.height > MAX_IMAGE_PIXELS:
                    raise UnsupportedWorkFileError
                width, height = original.size
                if original.getexif().get(274) in {5, 6, 7, 8}:
                    width, height = height, width
                if validate_dimensions is not None:
                    validate_dimensions(width, height)
                animated = getattr(original, "is_animated", False)
                # JPEG decoder subsampling avoids allocating the full high-resolution
                # canvas while retaining original dimensions in the media contract.
                original.draft("RGB", (1080, 1080))
                if original.width * original.height > MAX_DECODED_PIXELS:
                    raise UnsupportedWorkFileError
                image = ImageOps.exif_transpose(original).convert("RGBA")
                sample = image.resize(
                    (min(128, image.width), min(128, image.height)),
                    Image.Resampling.BOX,
                )
                background = Image.new("RGB", sample.size, "#eeeedc")
                background.paste(sample, mask=sample.getchannel("A"))
                rgb = background.resize((1, 1)).getpixel((0, 0))
                assert isinstance(rgb, tuple)
                color = "#{:02x}{:02x}{:02x}".format(*rgb)
                variants: list[tuple[int, bytes]] = []
                if not animated:
                    for target in sorted({min(width, w) for w in VARIANT_WIDTHS}):
                        resized = image.resize(
                            (target, max(1, round(height * target / width))),
                            Image.Resampling.LANCZOS,
                        )
                        output = BytesIO()
                        resized.save(output, "WEBP", quality=80, method=4)
                        variants.append((target, output.getvalue()))
                return width, height, color, variants
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise UnsupportedWorkFileError from error


class ArtworkMediaProcessor:
    def __init__(
        self, storage: WorkStorage,
        validate_dimensions: Callable[[int, int], None] | None = None,
        decoder: ImageDecoder | None = None,
    ) -> None:
        self._storage = storage
        self._validate_dimensions = validate_dimensions
        self._decoder = decoder or ImageDecoder()

    async def validate_exhibition_logo(self, path: str) -> None:
        await self.validate_logo_bytes(path, await self._storage.download_image(path))

    async def validate_logo_bytes(self, path: str, data: bytes) -> None:
        from src.entities.dto.exhibitions import ExhibitionError

        def validate() -> None:
            if len(data) > 2 * 1024 * 1024:
                raise ValueError
            with Image.open(BytesIO(data), formats=["PNG", "WEBP"]) as image:
                suffix = path.rsplit(".", 1)[-1]
                if (image.format != suffix.upper() or not 128 <= max(image.size) <= 2048
                        or getattr(image, "is_animated", False)):
                    raise ValueError
                image.load()

        try:
            await asyncio.to_thread(validate)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            await self._storage.delete_object(path)
            raise ExhibitionError(422, "Use a static PNG or WebP logo up to 2 MB, with a longest side of 128 to 2048 pixels.") from error

    async def prepare(self, path: str) -> ImageMedia:
        try:
            data = await self._storage.download_image(path)
        except httpx.HTTPError as error:
            raise StorageUploadError from error
        return await self.prepare_bytes(path, data)

    async def prepare_bytes(self, path: str, data: bytes) -> ImageMedia:
        return await self.store_rendered(path, await self.render(data))

    async def render(self, data: bytes) -> RenderedImage:
        return RenderedImage(*await asyncio.to_thread(
            self._decoder.run, render_image, data, self._validate_dimensions
        ))

    async def store_rendered(self, path: str, image: RenderedImage) -> ImageMedia:
        width, height, color, variants = image
        try:
            results = await asyncio.gather(
                *(
                    self._storage.upload_variant(f"{path}.feed-{w}.webp", content)
                    for w, content in variants
                ), return_exceptions=True,
            )
            for result in results:
                if isinstance(result, BaseException):
                    raise result
        except httpx.HTTPError as error:
            raise StorageUploadError from error
        sizes = [
            ImageSize(w=w, url=self._storage.public_url(f"{path}.feed-{w}.webp"))
            for w, _ in variants
        ]
        return ImageMedia(
            url=self._storage.public_url(path),
            width=width,
            height=height,
            dominantColor=color,
            sizes=sizes,
        )
