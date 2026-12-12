import math
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import av
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.photo_content_screening import CAPTIONS, PhotoContentScreening
from src.app.services.video_content_screening import VideoContentScreening
from src.entities.dto.video_screening import VIDEO_SCREENING_POLICY, VideoFrame, VideoReviewMatch
from src.infrastructure.integrations.work_video import prepare_video_for_screening
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository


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
    def __init__(self, first_score: float, second_score: float) -> None:
        self.model_name = f"test-video-content-{first_score}-{second_score}"
        self.scores = {
            "suggestive_intimacy": (first_score, 0.0),
            "ordinary_affection": (0.0, second_score),
        }

    async def embed_image_bytes(self, data: bytes) -> list[float]:
        raise AssertionError("Video review should batch its image inputs.")

    async def embed_tag_queries(self, queries: list[str]) -> list[list[float]]:
        assert queries == list(CAPTIONS.values())
        scores = [self.scores.get(key, (0.0, 0.0)) for key in CAPTIONS]
        return [[x, y, math.sqrt(1 - x**2 - y**2)] for x, y in scores]

    async def embed_video(self, validated_mp4: bytes) -> list[float]:
        assert validated_mp4 == b"clip"
        return [0.3, 0.7]

    async def embed_frame_images(self, frames: list[bytes]) -> list[list[float]]:
        assert frames == [b"first", b"second"]
        return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("first_score", "second_score", "expected"),
    [
        (0.39, 0.41, None),
        (0.42, 0.41, VideoReviewMatch(0, 0.42, "suggestive_intimacy")),
        (0.49, 0.60, VideoReviewMatch(2000, 0.60, "ordinary_affection")),
        (0.50, 0.50, VideoReviewMatch(0, 0.50, "suggestive_intimacy")),
    ],
)
async def test_uses_the_highest_qualifying_match_from_any_caption(
    first_score: float, second_score: float, expected: VideoReviewMatch | None,
) -> None:
    provider = Provider(first_score, second_score)
    service = VideoContentScreening(provider, PhotoContentScreening(provider),
        lambda _bytes, _mime: (b"clip", [VideoFrame(0, b"first"), VideoFrame(2000, b"second")]))
    result, frames = await service.scan(b"source", "video/mp4")
    assert result.clip_embedding == [0.3, 0.7]
    assert [frame.timestamp_ms for frame in frames] == [0, 2000]
    if expected is None:
        assert result.match is None
    else:
        assert result.match is not None
        assert result.match.similarity == pytest.approx(expected.similarity)
        assert result.match.timestamp_ms == expected.timestamp_ms
        assert result.match.caption_key == expected.caption_key


@pytest.mark.asyncio
async def test_retry_discards_an_old_screening_decision() -> None:
    session = AsyncMock(spec=AsyncSession)
    repo = SqlAlchemyWorkRepository(session, AsyncMock())
    session.execute.return_value = MagicMock()
    lookup = session.execute.return_value.mappings.return_value.first
    lookup.return_value = SimpleNamespace(embedding=[0.3, 0.7], moderation_result={"match": None})
    ids = (uuid4(), uuid4())
    assert await repo.video_screening_checkpoint(*ids, "digest", "model") is None

    lookup.return_value.moderation_result = {
        "policy": VIDEO_SCREENING_POLICY,
        "match": {"timestamp_ms": 2000, "similarity": 0.60, "caption_key": "ordinary_affection"},
    }
    checkpoint = await repo.video_screening_checkpoint(*ids, "digest", "model")
    assert checkpoint is not None
    assert checkpoint.match == VideoReviewMatch(2000, 0.60, "ordinary_affection")
