from io import BytesIO

import av
import pytest

from src.entities.exceptions.works import InvalidWorkVideoError
from src.infrastructure.integrations.work_video import prepare_video_embedding_clip, read_video_duration_ms


@pytest.mark.parametrize(("mime", "container", "codec"), [
    ("video/mp4", "mp4", "libx264"),
    ("video/webm", "webm", "libvpx"),
])
def test_video_normalization(mime: str, container: str, codec: str) -> None:
    original = BytesIO()
    with av.open(original, mode="w", format=container) as output:
        stream = output.add_stream(codec, rate=4)
        assert isinstance(stream, av.VideoStream)
        stream.width, stream.height, stream.pix_fmt = 320, 240, "yuv420p"
        for index in range(8):
            frame = av.VideoFrame(320, 240, "yuv420p")
            for plane in frame.planes:
                plane.update(bytes(plane.buffer_size))
            frame.pts = index
            output.mux(stream.encode(frame))
        output.mux(stream.encode())
    assert read_video_duration_ms(original.getvalue(), mime) == 2000
    clip = prepare_video_embedding_clip(original.getvalue(), mime)
    assert clip[4:8] == b"ftyp"
    with av.open(BytesIO(clip), mode="r") as normalized:
        assert len(list(normalized.decode(video=0))) == 4
    with pytest.raises(InvalidWorkVideoError, match="container_signature_or_mime_mismatch"):
        prepare_video_embedding_clip(original.getvalue(), "video/webm" if mime == "video/mp4" else "video/mp4")

def test_video_under_one_second_is_rejected() -> None:
    original = BytesIO()
    with av.open(original, mode="w", format="mp4") as output:
        stream = output.add_stream("libx264", rate=4)
        assert isinstance(stream, av.VideoStream)
        stream.width, stream.height, stream.pix_fmt = 320, 240, "yuv420p"
        for index in range(3):
            frame = av.VideoFrame(320, 240, "yuv420p")
            for plane in frame.planes:
                plane.update(bytes(plane.buffer_size))
            frame.pts = index
            output.mux(stream.encode(frame))
        output.mux(stream.encode())
    with pytest.raises(InvalidWorkVideoError, match="video_duration_out_of_range seconds=0.75"):
        prepare_video_embedding_clip(original.getvalue(), "video/mp4")
