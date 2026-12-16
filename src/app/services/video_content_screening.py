import asyncio
from collections.abc import Callable
from typing import Protocol

from src.app.services.media_processing import timed
from src.entities.moderation import ImageModerator
from src.entities.dto.video_screening import VideoFrame, VideoFrameEmbedding, VideoReviewMatch, VideoScreeningCheckpoint


class VideoFrameProvider(Protocol):
    model_name: str

    async def embed_video(self, validated_mp4: bytes) -> list[float]: ...
    async def embed_frame_images(self, frames: list[bytes]) -> list[list[float]]: ...


class VideoContentScreening:
    def __init__(
        self, provider: VideoFrameProvider | None, moderator: ImageModerator,
        prepare: Callable[[bytes, str], tuple[bytes, list[VideoFrame], int]],
    ) -> None:
        self.provider = provider
        self.moderator = moderator
        self.prepare = prepare

    async def _first_match(self, frames: list[VideoFrame]) -> VideoReviewMatch | None:
        # Starting a concurrent request would already send the next frame to AWS.
        for frame in frames:
            scores = await self.moderator.review_flags(frame.jpeg)
            if scores:
                category, confidence = max(scores.items(), key=lambda item: item[1])
                return VideoReviewMatch(frame.timestamp_ms, confidence, category)
        return None

    async def scan(self, data: bytes, mime: str) -> tuple[VideoScreeningCheckpoint, list[VideoFrameEmbedding]]:
        provider = self.provider
        if provider is None:
            raise RuntimeError("Video indexing requires Voyage.")
        clip, frames, duration_ms = await timed("video.extract", asyncio.to_thread(self.prepare, data, mime))
        if not frames:
            raise ValueError("No video frames available for moderation.")
        async with asyncio.TaskGroup() as tasks:
            clip_task = tasks.create_task(timed("video.embedding", provider.embed_video(clip)))
            vectors = tasks.create_task(timed("video.frames", provider.embed_frame_images([frame.jpeg for frame in frames])))
            review = tasks.create_task(timed("video.moderation", self._first_match(frames)))
        embeddings = [
            VideoFrameEmbedding(frame.timestamp_ms, vector)
            for frame, vector in zip(frames, vectors.result(), strict=True)
        ]
        return VideoScreeningCheckpoint(clip_task.result(), review.result(), duration_ms), embeddings
