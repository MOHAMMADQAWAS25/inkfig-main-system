import math
from io import BytesIO

import av
import pytest

from src.app.services.photo_content_screening import CAPTIONS, PhotoContentScreening
from src.app.services.video_content_screening import VideoContentScreening
from src.entities.dto.video_screening import VideoFrame
from src.infrastructure.integrations.work_video import prepare_video_for_screening


@pytest.mark.parametrize(("seconds", "expected"), [(1, [0]), (5, [0, 2000, 4000]), (20, list(range(0, 20000, 2000)))])
def test_records_original_timestamps_for_each_sampled_interval(seconds: int, expected: list[int]) -> None:
    source = BytesIO()
    with av.open(source, mode="w", format="mp4") as output:
        track = output.add_stream("libx264", rate=4)
        assert isinstance(track, av.VideoStream)
        track.width, track.height, track.pix_fmt = 64, 64, "yuv420p"
        for index in range(seconds * 4):
            frame = av.VideoFrame(track.width, track.height, track.pix_fmt)
            for plane in frame.planes:
                plane.update(bytes(plane.buffer_size))
            frame.pts = index
            output.mux(track.encode(frame))
        output.mux(track.encode())
    clip, frames = prepare_video_for_screening(source.getvalue(), "video/mp4")
    assert clip[4:8] == b"ftyp"
    assert [frame.timestamp_ms for frame in frames] == expected
    assert all(frame.jpeg.startswith(b"\xff\xd8") for frame in frames)
    with av.open(BytesIO(clip), mode="r") as normalized:
        assert len(list(normalized.decode(video=0))) == seconds * 2


class Provider:
    def __init__(self, explicit_score: float) -> None:
        self.model_name = f"test-video-content-{explicit_score}"
        self.explicit_score = explicit_score

    async def embed_image_bytes(self, data: bytes) -> list[float]:
        raise AssertionError("Video review should batch its image inputs.")

    async def embed_tag_queries(self, queries: list[str]) -> list[list[float]]:
        assert queries == list(CAPTIONS.values())
        score = self.explicit_score
        return [[score, math.sqrt(1-score**2)] if key == "explicit_sexual_activity" else [1.0, 0.0]
                for key in CAPTIONS]

    async def embed_video(self, validated_mp4: bytes) -> list[float]:
        assert validated_mp4 == b"clip"
        return [0.3, 0.7]

    async def embed_frame_images(self, frames: list[bytes]) -> list[list[float]]:
        assert frames == [b"first", b"second"]
        return [[1.0, 0.0], [1.0, 0.0]]


@pytest.mark.asyncio
@pytest.mark.parametrize("cutoff", [0.41, 0.42])
async def test_report_only_explicit_match_and_keep_clip_and_frame_vectors(cutoff: float) -> None:
    provider = Provider(cutoff)
    service = VideoContentScreening(provider, PhotoContentScreening(provider),
        lambda _bytes, _mime: (b"clip", [VideoFrame(0, b"first"), VideoFrame(2000, b"second")]))
    result, frames = await service.scan(b"source", "video/mp4")
    assert result.clip_embedding == [0.3, 0.7]
    assert [frame.timestamp_ms for frame in frames] == [0, 2000]
    if cutoff == 0.41:
        assert result.match is None
    else:
        assert result.match is not None
        assert result.match.similarity == pytest.approx(0.42)
        assert result.match.timestamp_ms == 0
