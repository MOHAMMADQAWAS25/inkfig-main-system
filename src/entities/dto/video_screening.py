from dataclasses import dataclass


VIDEO_SCREENING_POLICY = "rekognition-50-v1"


@dataclass(frozen=True)
class VideoFrame:
    timestamp_ms: int
    jpeg: bytes


@dataclass(frozen=True)
class VideoFrameEmbedding:
    timestamp_ms: int
    embedding: list[float]


@dataclass(frozen=True)
class VideoReviewMatch:
    timestamp_ms: int
    similarity: float
    caption_key: str


@dataclass(frozen=True)
class VideoScreeningCheckpoint:
    clip_embedding: list[float]
    match: VideoReviewMatch | None
    duration_ms: int | None = None  # Absent on pre-migration retry checkpoints.
