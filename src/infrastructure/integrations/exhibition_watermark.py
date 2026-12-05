from io import BytesIO
from math import ceil
from pathlib import Path

from arabic_reshaper import reshape  # type: ignore[import-untyped]
from bidi import get_display  # type: ignore[import-untyped]
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageSequence, features

RENDER_VERSION = 4
PREVIEW_CHECKED_VERSION = 5
PREVIEW_READY_VERSION = 6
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


def render_exhibition_image(
    source: Image.Image, logo: Image.Image, exhibition_name: str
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
    data: bytes, mime_type: str, logo: Image.Image, exhibition_name: str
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
            encoder.time_base = video.time_base
            encoder.options = (
                {"preset": "veryfast", "crf": "21", "tune": "zerolatency"} if mp4
                else {"deadline": "realtime", "cpu-used": "6", "crf": "29", "b": "0"}
            )
            audio = {
                stream.index: target.add_stream_from_template(stream)
                for stream in source.streams.audio
            }
            overlay, position = exhibition_watermark((video.width, video.height), logo, exhibition_name)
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
                    pixels.alpha_composite(overlay, position)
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
