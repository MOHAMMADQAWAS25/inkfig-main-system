from fractions import Fraction
from io import BytesIO
from time import monotonic

from src.entities.exceptions.works import InvalidWorkVideoError
from src.entities.work_video_rules import MAX_VIDEO_BYTES, MAX_VIDEO_SECONDS, MIN_VIDEO_SECONDS


def prepare_video_embedding_clip(data: bytes, mime_type: str) -> bytes:
    import av

    if not 0 < len(data) <= MAX_VIDEO_BYTES:
        raise InvalidWorkVideoError
    is_mp4 = mime_type == "video/mp4" and data[4:8] == b"ftyp"
    is_webm = mime_type == "video/webm" and data[:4] == b"\x1a\x45\xdf\xa3"
    if not (is_mp4 or is_webm):
        raise InvalidWorkVideoError
    format_name = "mov" if is_mp4 else "webm"
    deadline = monotonic() + 7
    output = BytesIO()
    try:
        with av.open(BytesIO(data), mode="r", format=format_name, options={"enable_drefs": "0"}) as source:
            streams = source.streams.video
            duration = source.duration
            if (
                not streams
                or duration is None
                or not MIN_VIDEO_SECONDS <= duration / av.time_base <= MAX_VIDEO_SECONDS
            ):
                raise InvalidWorkVideoError
            stream = streams[0]
            if stream.codec_context.name not in ({"h264"} if is_mp4 else {"vp8", "vp9", "av1"}):
                raise InvalidWorkVideoError
            short, long = sorted((stream.width, stream.height))
            if short < 2 or short > 1080 or long > 1920:
                raise InvalidWorkVideoError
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
                for index, frame in enumerate(source.decode(stream)):
                    if index >= 1200 or monotonic() > deadline or frame.time is None:
                        raise InvalidWorkVideoError
                    if first_time is None:
                        first_time = frame.time
                    time = frame.time - first_time
                    if time > MAX_VIDEO_SECONDS + 0.05:
                        raise InvalidWorkVideoError
                    if time < next_time or count >= 40:
                        continue
                    reduced = frame.reformat(width=width, height=height, format="yuv420p")
                    reduced.pts, reduced.time_base = count, Fraction(1, 2)
                    target.mux(encoded.encode(reduced))
                    count += 1
                    next_time = time + 0.5
                if not count:
                    raise InvalidWorkVideoError
                target.mux(encoded.encode())
    except (av.FFmpegError, OSError, ValueError, OverflowError) as error:
        raise InvalidWorkVideoError from error
    return output.getvalue()
