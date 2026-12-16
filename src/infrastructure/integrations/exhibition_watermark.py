from collections.abc import Callable
from io import BytesIO
from math import ceil
from pathlib import Path

from arabic_reshaper import reshape  # type: ignore[import-untyped]
from bidi import get_display  # type: ignore[import-untyped]
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageSequence, features

RENDER_VERSION = 4
PREVIEW_CHECKED_VERSION = 5
PREVIEW_READY_VERSION = 6
LEGACY_LOGO_PREVIEW_READY_VERSION = 9
LOGO_RENDER_VERSION = 10
PLATE_SCALE = 1.65
PREVIEW_WIDTHS = (236, 474, 736)
MARK_OPACITY = 0.62
FONT_PATH = Path(__file__).with_name("DejaVuSans.ttf")


def _name_mark(name: str, width: int, height: int) -> Image.Image:
    words = name.split()
    if len(words) > 1 and (len(name) > 18 or (len(words[-1]) == 4 and words[-1].isdigit())):
        split = len(words) - 1 if len(words[-1]) == 4 and words[-1].isdigit() else min(
            range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:])))
        )
        label = " ".join(words[:split]) + "\n" + " ".join(words[split:])
    else:
        label = " ".join(words)
    if not features.check_feature("raqm"):
        label = "\n".join(get_display(reshape(line)) for line in label.splitlines())
    font = ImageFont.truetype(str(FONT_PATH), 64)
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    left, top, right, bottom = draw.multiline_textbbox((0, 0), label, font=font, spacing=10)
    if right <= left or bottom <= top:
        return Image.new("RGBA", (1, 1))
    text_image = Image.new("RGBA", (ceil(right - left), ceil(bottom - top)))
    ImageDraw.Draw(text_image).multiline_text(
        (-left, -top), label, font=font, spacing=10, fill=(255, 255, 255, 255)
    )
    scale = min(width / text_image.width, height / text_image.height)
    return text_image.resize(
        (max(1, round(text_image.width * scale)), max(1, round(text_image.height * scale))),
        Image.Resampling.LANCZOS,
    )


def exhibition_watermark(
    size: tuple[int, int], logo: Image.Image, exhibition_name: str
) -> tuple[Image.Image, tuple[int, int]]:
    """Prepare one transparent mark for an image or all frames of a video."""
    width, height = size
    short_side = min(width, height)
    margin = round(short_side * 0.024)
    logo_height = max(1, min(height - 2 * margin, round(short_side * 0.074)))
    available = max(1, width - 2 * margin)
    scale = min(available / logo.width, logo_height / logo.height)
    logo_image = logo.convert("RGBA").resize(
        (max(1, round(logo.width * scale)), max(1, round(logo.height * scale))),
        Image.Resampling.LANCZOS,
    )
    gap = max(1, round(logo_height * 0.28))
    divider = max(1, round(logo_height * 0.025))
    name_width = min(round(short_side * 0.38), available - logo_image.width - 2 * gap - divider)
    overlay = logo_image
    if exhibition_name.strip() and name_width > 0:
        label = _name_mark(exhibition_name, name_width, max(1, round(logo_height * 0.78)))
        divider_height = max(1, round(logo_height * 0.82))
        overlay = Image.new("RGBA", (logo_image.width + 2 * gap + divider + label.width, logo_height))
        overlay.alpha_composite(logo_image, (0, (logo_height - logo_image.height) // 2))
        separator = Image.new("RGBA", (divider, divider_height), "white")
        overlay.alpha_composite(separator, (logo_image.width + gap, (logo_height - divider_height) // 2))
        overlay.alpha_composite(label, (logo_image.width + 2 * gap + divider, (logo_height - label.height) // 2))
    overlay.putalpha(overlay.getchannel("A").point(lambda value: round(value * MARK_OPACITY)))
    return overlay, (margin, height - margin - overlay.height)


def _prepare_logo_plate(
    size: tuple[int, int], inkfig_logo: Image.Image, exhibition_logo: Image.Image, name: str
) -> Callable[[Image.Image], Image.Image]:
    """Prepare fixed assets once per render. Only the blurred background changes per frame."""
    unit = min(size)
    if unit < 24:
        return lambda artwork: artwork
    height = max(1, round(unit * 0.048 * PLATE_SCALE))
    margin = max(1, round(unit * 0.022))
    gap = max(1, round(height * 0.20))
    padding = max(1, round(height * 0.24))

    def fit_logo(source_logo: Image.Image, width: int) -> Image.Image:
        logo = source_logo.convert("RGBA")
        box = logo.getchannel("A").point(lambda a: 255 if a >= 40 else 0).getbbox()
        if box:
            logo = logo.crop(box)
        ratio = min(max(1, width) / logo.width, height / logo.height)
        fitted = (max(1, round(logo.width * ratio)), max(1, round(logo.height * ratio)))
        return logo.resize(fitted, Image.Resampling.LANCZOS)

    brand = fit_logo(inkfig_logo, round(height * 1.6))
    exhibition = fit_logo(exhibition_logo, height)
    divider = Image.new(
        "RGBA", (max(1, round(height * 0.023)), max(1, round(height * 0.72))),
        (255, 255, 255, 200),
    )
    label = _name_mark(name, max(1, round(unit * 0.32 * PLATE_SCALE)), max(1, round(height * 0.74)))
    elements = (brand, divider, exhibition, label)
    width = sum(item.width for item in elements) + 3 * gap + 2 * padding
    plate_height = height + 2 * padding
    if width + 2 * margin > size[0] or plate_height + 2 * margin > size[1]:
        return lambda artwork: artwork
    x, y = margin, size[1] - margin - plate_height

    # Blur the actual artwork under the plate with an overscan margin.
    radius = max(1, round(height * 0.14))
    overscan = 3 * radius
    bounds = (max(0, x - overscan), max(0, y - overscan),
              min(size[0], x + width + overscan),
              min(size[1], y + plate_height + overscan))
    shade = Image.new("RGBA", (width, plate_height), (16, 17, 20, 153))
    mask = Image.new("L", shade.size)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, width - 1, plate_height - 1), radius=max(1, round(height * 0.24)), fill=255
    )
    inner_x, inner_y = x - bounds[0], y - bounds[1]

    def apply(artwork: Image.Image) -> Image.Image:
        blur = artwork.crop(bounds).filter(ImageFilter.GaussianBlur(radius))
        plate = blur.crop((inner_x, inner_y, inner_x + width, inner_y + plate_height))
        plate.alpha_composite(shade)
        offset = padding
        for element in elements:
            plate.alpha_composite(element, (offset, (plate_height - element.height) // 2))
            offset += element.width + gap
        artwork.paste(plate, (x, y), mask)
        return artwork

    return apply


def render_exhibition_image(
    source: Image.Image, logo: Image.Image, exhibition_name: str, exhibition_logo: Image.Image | None = None
) -> bytes:
    """Encode a marked WebP while preserving the original and GIF timing."""
    output = BytesIO()
    count = getattr(source, "n_frames", 1)
    # Pillow holds animation frames in memory while encoding them.
    pixels = source.width * source.height * count
    scale = min(1.0, (24_000_000 / pixels) ** 0.5) if count > 1 else 1.0

    def mark(frame: Image.Image) -> Image.Image:
        artwork = ImageOps.exif_transpose(frame).convert("RGBA")
        if scale < 1.0:
            artwork = artwork.resize(
                (max(1, round(artwork.width * scale)), max(1, round(artwork.height * scale))),
                Image.Resampling.LANCZOS,
            )
        if exhibition_logo is not None:
            return _prepare_logo_plate(artwork.size, logo, exhibition_logo, exhibition_name)(artwork)
        overlay, position = exhibition_watermark(artwork.size, logo, exhibition_name)
        artwork.alpha_composite(overlay, position)
        return artwork

    if count == 1:
        mark(source).save(output, "WEBP", quality=90, method=4)
    else:
        frames, durations = [], []
        loop = source.info.get("loop", 1)
        for frame in ImageSequence.Iterator(source):
            durations.append(max(1, frame.info.get("duration", 100)))
            frames.append(mark(frame))
        frames[0].save(output, "WEBP", save_all=True, append_images=frames[1:],
                       duration=durations, loop=loop, quality=90, method=4)
    return output.getvalue()


def render_exhibition_previews(data: bytes) -> list[tuple[int, bytes]]:
    """Create card previews from the already watermarked image, preserving animation by fallback."""
    with Image.open(BytesIO(data)) as image:
        if getattr(image, "is_animated", False):
            return []
        previews = []
        for target in PREVIEW_WIDTHS:
            width = min(target, image.width)
            output = BytesIO()
            image.resize(
                (width, max(1, round(image.height * width / image.width))), Image.Resampling.LANCZOS,
            ).save(output, "WEBP", quality=80, method=4)
            previews.append((target, output.getvalue()))
            if width == image.width:
                break
        return previews


def render_exhibition_video(
    data: bytes, mime_type: str, logo: Image.Image, exhibition_name: str, exhibition_logo: Image.Image | None = None
) -> bytes:
    """Burn in the watermark on every video frame and remux original audio."""
    import av

    from src.entities.exceptions.works import InvalidWorkVideoError
    from src.entities.work_video_rules import MAX_VIDEO_BYTES, MAX_VIDEO_SECONDS

    mp4 = mime_type == "video/mp4" and data[4:8] == b"ftyp"
    webm = mime_type == "video/webm" and data[:4] == b"\x1a\x45\xdf\xa3"
    if not (mp4 or webm) or not 0 < len(data) <= MAX_VIDEO_BYTES:
        raise InvalidWorkVideoError

    output = BytesIO()
    try:
        with (
            av.open(BytesIO(data), mode="r", format="mov" if mp4 else "webm",
                    options={"enable_drefs": "0"}) as source,
            av.open(output, "w", format="mp4" if mp4 else "webm") as target,
        ):
            if not source.streams.video or not source.duration or not (
                0 < source.duration <= (MAX_VIDEO_SECONDS + 0.05) * av.time_base
            ):
                raise InvalidWorkVideoError
            video = source.streams.video[0]
            short, long = sorted((video.width, video.height))
            if not (2 <= short <= 1080 and long <= 1920) or video.time_base is None:
                raise InvalidWorkVideoError
            encoder = target.add_stream(
                "libx264" if mp4 else "libvpx-vp9", rate=video.average_rate or 30
            )
            assert isinstance(encoder, av.VideoStream)
            encoder.width, encoder.height = video.width + video.width % 2, video.height + video.height % 2
            encoder.pix_fmt = "yuv420p"
            # Average frame rate can round adjacent variable-rate frames to the same DTS.
            # Set the codec clock as well as the output stream clock before encoding.
            encoder.time_base = video.time_base
            encoder.codec_context.time_base = video.time_base
            encoder.options = (
                {"preset": "veryfast", "crf": "21", "tune": "zerolatency"} if mp4
                else {"deadline": "realtime", "cpu-used": "6", "crf": "29", "b": "0"}
            )
            audio = {
                stream.index: target.add_stream_from_template(stream)
                for stream in source.streams.audio
            }
            size = (video.width, video.height)
            if exhibition_logo is None:
                overlay, position = exhibition_watermark(size, logo, exhibition_name)

                def apply_mark(pixels: Image.Image, /) -> Image.Image:
                    pixels.alpha_composite(overlay, position)
                    return pixels
            else:
                apply_mark = _prepare_logo_plate(size, logo, exhibition_logo, exhibition_name)
            frames = 0
            for packet in source.demux(video, *source.streams.audio):
                if packet.stream.index in audio:
                    if packet.dts is not None:
                        packet.stream = audio[packet.stream.index]
                        target.mux(packet)
                    continue
                for frame in packet.decode():
                    if not isinstance(frame, av.VideoFrame):
                        raise InvalidWorkVideoError
                    frames += 1
                    if frames > 1200 or frame.pts is None or frame.time_base is None:
                        raise InvalidWorkVideoError
                    pixels = frame.to_image().convert("RGBA")
                    if pixels.size != size:
                        raise InvalidWorkVideoError
                    apply_mark(pixels)
                    encoded = av.VideoFrame.from_image(pixels.convert("RGB")).reformat(
                        width=encoder.width, height=encoder.height, format=encoder.pix_fmt
                    )
                    encoded.pts, encoded.time_base = frame.pts, frame.time_base
                    target.mux(encoder.encode(encoded))
            if not frames:
                raise InvalidWorkVideoError
            target.mux(encoder.encode())
    except (av.FFmpegError, OSError, ValueError, OverflowError) as error:
        raise InvalidWorkVideoError from error
    return output.getvalue()
