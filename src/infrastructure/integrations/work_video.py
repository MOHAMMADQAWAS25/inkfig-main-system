from fractions import Fraction
from io import BytesIO
from time import monotonic

from src.entities.dto.video_screening import VideoFrame
from src.entities.exceptions.works import InvalidWorkVideoError
from src.entities.work_video_rules import MAX_VIDEO_BYTES, MAX_VIDEO_SECONDS, MIN_VIDEO_SECONDS


def _container_format(data: bytes, mime_type: str) -> str:
    if not 0 < len(data) <= MAX_VIDEO_BYTES:
        raise InvalidWorkVideoError(f"file_size_out_of_range bytes={len(data)} max_bytes={MAX_VIDEO_BYTES}")
    is_mp4 = mime_type == "video/mp4" and data[4:8] == b"ftyp"
    is_webm = mime_type == "video/webm" and data[:4] == b"\x1a\x45\xdf\xa3"
    if not (is_mp4 or is_webm):
        raise InvalidWorkVideoError("container_signature_or_mime_mismatch")
    return "mov" if is_mp4 else "webm"


def _duration_ms(duration: int | None, time_base: int) -> int:
    if duration is None:
        raise InvalidWorkVideoError("video_duration_missing")
    seconds = duration / time_base
    if not MIN_VIDEO_SECONDS <= seconds <= MAX_VIDEO_SECONDS:
        raise InvalidWorkVideoError(f"video_duration_out_of_range seconds={seconds}")
    # Match the player badge's round-up, including sub-millisecond fractions.
    return (duration * 1000 + time_base - 1) // time_base


def read_video_duration_ms(data: bytes, mime_type: str) -> int:
    """Header-only probe for existing files and pre-duration retry checkpoints."""
    import av

    try:
        with av.open(BytesIO(data), mode="r", format=_container_format(data, mime_type),
                     options={"enable_drefs": "0"}) as source:
            if not source.streams.video:
                raise InvalidWorkVideoError("video_stream_missing")
            return _duration_ms(source.duration, av.time_base)
    except (av.FFmpegError, OSError, ValueError, OverflowError) as error:
        raise InvalidWorkVideoError("video_metadata_unreadable") from error


def prepare_video_embedding_clip(data: bytes, mime_type: str) -> bytes:
    clip, _, _ = _prepare(data, mime_type, sample_for_review=False)
    return clip


def prepare_video_for_screening(data: bytes, mime_type: str) -> tuple[bytes, list[VideoFrame], int]:
    return _prepare(data, mime_type, sample_for_review=True)


def _prepare(data: bytes, mime_type: str, *, sample_for_review: bool) -> tuple[bytes, list[VideoFrame], int]:
    import av

    format_name = _container_format(data, mime_type)
    deadline = monotonic() + 7
    output = BytesIO()
    samples: list[VideoFrame] = []
    try:
        with av.open(BytesIO(data), mode="r", format=format_name, options={"enable_drefs": "0"}) as source:
            streams = source.streams.video
            duration = source.duration
            if not streams:
                raise InvalidWorkVideoError("video_stream_missing")
            duration_ms = _duration_ms(duration, av.time_base)
            stream = streams[0]
            if stream.codec_context.name not in ({"h264"} if format_name == "mov" else {"vp8", "vp9", "av1"}):
                raise InvalidWorkVideoError(f"unsupported_video_codec codec={stream.codec_context.name}")
            short, long = sorted((stream.width, stream.height))
            if short < 2 or short > 1080 or long > 1920:
                raise InvalidWorkVideoError(f"video_dimensions_out_of_range width={stream.width} height={stream.height}")
            stream.thread_count = 1
            scale = min(1, 640 / long)
            width, height = (max(2, int(size * scale) // 2 * 2) for size in (stream.width, stream.height))
            with av.open(output, mode="w", format="mp4") as target:
                encoded = target.add_stream("libx264", rate=2)
                assert isinstance(encoded, av.VideoStream)
                encoded.width, encoded.height, encoded.pix_fmt = width, height, "yuv420p"
                encoded.thread_count = 1
                encoded.options = {"preset": "ultrafast"}
                count, first_time, next_time = 0, None, 0.0
                last_review_interval = -1
                for index, frame in enumerate(source.decode(stream)):
                    if index >= 1200:
                        raise InvalidWorkVideoError(f"frame_limit_exceeded frame_index={index}")
                    if monotonic() > deadline:
                        raise InvalidWorkVideoError(f"frame_processing_deadline_exceeded frame_index={index} budget_seconds=7")
                    if frame.time is None:
                        raise InvalidWorkVideoError(f"frame_timestamp_missing frame_index={index}")
                    if first_time is None:
                        first_time = frame.time
                    time = frame.time - first_time
                    if time > MAX_VIDEO_SECONDS + 0.05:
                        raise InvalidWorkVideoError(f"frame_timestamp_out_of_range frame_index={index} elapsed_seconds={time}")
                    interval = int(time // 2)
                    if sample_for_review and 0 <= interval < 10 and interval > last_review_interval:
                        image = frame.reformat(width=width, height=height, format="rgb24").to_image()
                        jpeg = BytesIO()
                        image.save(jpeg, format="JPEG", quality=88, optimize=True)
                        samples.append(VideoFrame(round(time * 1000), jpeg.getvalue()))
                        last_review_interval = interval
                    if time < next_time or count >= 40:
                        continue
                    reduced = frame.reformat(width=width, height=height, format="yuv420p")
                    reduced.pts, reduced.time_base = count, Fraction(1, 2)
                    target.mux(encoded.encode(reduced))
                    count += 1
                    next_time = time + 0.5
                if not count:
                    raise InvalidWorkVideoError("no_video_frames_encoded")
                target.mux(encoded.encode())
    except (av.FFmpegError, OSError, ValueError, OverflowError) as error:
        raise InvalidWorkVideoError(f"media_processing_error exception_type={type(error).__name__} errno={getattr(error, 'errno', None)}") from error
    return output.getvalue(), samples, duration_ms
