from io import BytesIO

from PIL import Image, ImageOps, ImageSequence

RENDER_VERSION = 3


def exhibition_watermark(
    size: tuple[int, int], logo: Image.Image, banner: Image.Image | None
) -> tuple[Image.Image, tuple[int, int]]:
    """Prepare one transparent overlay for an image or all frames of a video."""
    width, height = size
    margin = max(0, round(min(width, height) * 0.024))
    available_width = max(1, width - 2 * margin)
    logo_height = max(1, min(height - 2 * margin, round(min(width, height) * 0.074)))
    banner_height = max(1, min(height - 2 * margin, round(min(width, height) * 0.089)))
    max_banner_width = min(round(banner_height * 2), available_width // 4)
    gap = max(1, round(logo_height * 0.28))
    thumbnail = None
    if banner is not None and max_banner_width and available_width > max_banner_width + 2 * gap + max(1, round(logo_height * 0.025)):
        source = ImageOps.exif_transpose(banner).convert("RGBA")
        banner_scale = min(max_banner_width / source.width, banner_height / source.height)
        thumbnail = source.resize(
            (max(1, round(source.width * banner_scale)), max(1, round(source.height * banner_scale))),
            Image.Resampling.LANCZOS,
        )
    divider = max(1, round(logo_height * 0.025))
    banner_space = thumbnail.width + 2 * gap + divider if thumbnail is not None else 0

    scale = min((available_width - banner_space) / logo.width, logo_height / logo.height)
    logo_image = logo.convert("RGBA").resize(
        (max(1, round(logo.width * scale)), max(1, round(logo.height * scale))),
        Image.Resampling.LANCZOS,
    )
    logo_image.putalpha(logo_image.getchannel("A").point(lambda value: round(value * 0.62)))
    mark_height = max(logo_image.height, thumbnail.height if thumbnail is not None else 0)
    overlay = Image.new("RGBA", (logo_image.width + banner_space, mark_height))
    overlay.alpha_composite(logo_image, (0, (mark_height - logo_image.height) // 2))
    if thumbnail is not None:
        thumbnail.putalpha(thumbnail.getchannel("A").point(lambda value: round(value * 0.62)))
        divider_height = max(1, round(mark_height * 0.72))
        separator = Image.new("RGBA", (divider, divider_height), (255, 247, 224, 138))
        overlay.alpha_composite(separator, (logo_image.width + gap, (mark_height - divider_height) // 2))
        overlay.alpha_composite(thumbnail, (logo_image.width + 2 * gap + divider, (mark_height - thumbnail.height) // 2))
    return overlay, (margin, height - margin - mark_height)


def render_exhibition_image(
    source: Image.Image, logo: Image.Image, banner: Image.Image | None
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
        overlay, position = exhibition_watermark(artwork.size, logo, banner)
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



def render_exhibition_video(
    data: bytes, mime_type: str, logo: Image.Image, banner: Image.Image | None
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
            overlay, position = exhibition_watermark((video.width, video.height), logo, banner)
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
