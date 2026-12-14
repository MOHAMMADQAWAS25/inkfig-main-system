from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import av
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.integrations.rekognition import review_flags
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
    clip, frames, duration = prepare_video_for_screening(source.getvalue(), "video/mp4")
    assert duration == seconds * 1000
    assert clip[4:8] == b"ftyp"
    assert [frame.timestamp_ms for frame in frames] == expected
    assert all(frame.jpeg.startswith(b"\xff\xd8") for frame in frames)
    with av.open(BytesIO(clip), mode="r") as normalized:
        assert len(list(normalized.decode(video=0))) == seconds * 2


class Provider:
    model_name = "test-video"

    def __init__(self, first_score: float, second_score: float) -> None:
        self.scores = {b"first": ("Explicit", first_score), b"second": ("Violence", second_score)}
        self.checked: list[bytes] = []

    async def review_flags(self, data: bytes) -> dict[str, float]:
        self.checked.append(data)
        category, score = self.scores[data]
        return review_flags({"ModerationLabels": [{"Name": category, "Confidence": 100 * score}]})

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
        (0.42, 0.4999, None),
        (0.50, 0.41, VideoReviewMatch(0, 0.50, "rekognition:Explicit")),
        (0.01, 0.50, VideoReviewMatch(2000, 0.50, "rekognition:Violence")),
        (0.55, 0.60, VideoReviewMatch(0, 0.55, "rekognition:Explicit")),
        (0.50, 0.50, VideoReviewMatch(0, 0.50, "rekognition:Explicit")),
    ],
)
async def test_stops_at_the_first_qualifying_sample(
    first_score: float, second_score: float, expected: VideoReviewMatch | None,
) -> None:
    provider = Provider(first_score, second_score)
    service = VideoContentScreening(provider, provider,
        lambda _bytes, _mime: (b"clip", [VideoFrame(0, b"first"), VideoFrame(2000, b"second")], 3456))
    result, frames = await service.scan(b"source", "video/mp4")
    assert provider.checked == ([b"first"] if first_score >= 0.50 else [b"first", b"second"])
    assert result.duration_ms == 3456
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
@pytest.mark.parametrize("match_index", [0, 4, 9, None])
async def test_only_sends_samples_through_first_hit_to_rekognition(match_index: int | None) -> None:
    samples = [VideoFrame(i * 2000, bytes([i])) for i in range(10)]
    moderator = AsyncMock()
    provider = AsyncMock()
    provider.embed_video.return_value = [0.1]
    provider.embed_frame_images.return_value = [[float(i)] for i in range(10)]
    moderator.review_flags.side_effect = [
        {"rekognition:Violence": 0.51, "rekognition:Explicit": 0.8} if i == match_index else {}
        for i in range(10)
    ]
    service = VideoContentScreening(provider, moderator, lambda *_: (b"clip", samples, 20000))
    result, vectors = await service.scan(b"source", "video/mp4")
    count = 10 if match_index is None else match_index + 1
    assert [call.args[0] for call in moderator.review_flags.call_args_list] == [
        sample.jpeg for sample in samples[:count]
    ]
    assert [v.timestamp_ms for v in vectors] == [s.timestamp_ms for s in samples]
    assert result.match == (
        None if match_index is None else VideoReviewMatch(match_index * 2000, 0.8, "rekognition:Explicit")
    )


@pytest.mark.asyncio
async def test_retry_discards_an_old_screening_decision() -> None:
    session = AsyncMock(spec=AsyncSession)
    repo = SqlAlchemyWorkRepository(session, AsyncMock())
    session.execute.return_value = MagicMock()
    lookup = session.execute.return_value.mappings.return_value.first
    lookup.return_value = SimpleNamespace(embedding=[0.3, 0.7], moderation_result={"match": None})
    ids = (uuid4(), uuid4())
    assert await repo.video_screening_checkpoint(*ids, "digest", "model") is None

    lookup.return_value.moderation_result = {"policy": "all-captions-v1", "match": None}
    assert await repo.video_screening_checkpoint(*ids, "digest", "model") is None
    lookup.return_value.moderation_result = {
        "policy": VIDEO_SCREENING_POLICY,
        "match": {"timestamp_ms": 2000, "similarity": 0.60, "caption_key": "rekognition:Violence"},
    }
    checkpoint = await repo.video_screening_checkpoint(*ids, "digest", "model")
    assert checkpoint is not None
    assert checkpoint.match == VideoReviewMatch(2000, 0.60, "rekognition:Violence")
    assert checkpoint.duration_ms is None
    lookup.return_value.moderation_result["duration_ms"] = 4567
    resumed = await repo.video_screening_checkpoint(*ids, "digest", "model")
    assert resumed is not None and resumed.duration_ms == 4567
