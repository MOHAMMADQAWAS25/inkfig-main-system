from dataclasses import dataclass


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


@dataclass(frozen=True)
class VideoScreeningCheckpoint:
    clip_embedding: list[float]
    match: VideoReviewMatch | None
