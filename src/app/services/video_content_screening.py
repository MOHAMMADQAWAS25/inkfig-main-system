import asyncio
from collections.abc import Callable
from typing import Protocol

from src.entities.moderation import ImageModerator
from src.entities.dto.video_screening import VideoFrame, VideoFrameEmbedding, VideoReviewMatch, VideoScreeningCheckpoint


class VideoFrameProvider(Protocol):
    model_name: str

    async def embed_video(self, validated_mp4: bytes) -> list[float]: ...
    async def embed_frame_images(self, frames: list[bytes]) -> list[list[float]]: ...


class VideoContentScreening:
    def __init__(
        self, provider: VideoFrameProvider | None, moderator: ImageModerator,
        prepare: Callable[[bytes, str], tuple[bytes, list[VideoFrame]]],
    ) -> None:
        self.provider = provider
        self.moderator = moderator
        self.prepare = prepare

    async def scan(self, data: bytes, mime: str) -> tuple[VideoScreeningCheckpoint, list[VideoFrameEmbedding]]:
        provider = self.provider
        if provider is None:
            raise RuntimeError("Video indexing requires Voyage.")
        clip, frames = await asyncio.to_thread(self.prepare, data, mime)
        if not frames:
            raise ValueError("No video frames available for moderation.")
        # Bound Rekognition concurrency per upload. Keep frame order for stable ties.
        slots = asyncio.Semaphore(3)

        async def check(frame: VideoFrame) -> dict[str, float]:
            async with slots:
                return await self.moderator.review_flags(frame.jpeg)

        async with asyncio.TaskGroup() as tasks:
            clip_task = tasks.create_task(provider.embed_video(clip))
            vectors = tasks.create_task(provider.embed_frame_images([frame.jpeg for frame in frames]))
            reviews = [tasks.create_task(check(frame)) for frame in frames]
        match = None
        embeddings = []
        for frame, vector, review in zip(frames, vectors.result(), reviews, strict=True):
            embeddings.append(VideoFrameEmbedding(frame.timestamp_ms, vector))
            scores = review.result()
            if scores:
                category, confidence = max(scores.items(), key=lambda item: item[1])
                if match is None or confidence > match.similarity:
                    match = VideoReviewMatch(frame.timestamp_ms, confidence, category)
        return VideoScreeningCheckpoint(clip_task.result(), match), embeddings
