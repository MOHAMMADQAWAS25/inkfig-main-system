import asyncio
from collections.abc import Callable
from typing import Protocol

from src.app.services.photo_content_screening import PhotoContentScreening, flagged_captions
from src.entities.dto.video_screening import VideoFrame, VideoFrameEmbedding, VideoReviewMatch, VideoScreeningCheckpoint


class VideoFrameProvider(Protocol):
    model_name: str

    async def embed_video(self, validated_mp4: bytes) -> list[float]: ...
    async def embed_frame_images(self, frames: list[bytes]) -> list[list[float]]: ...


class VideoContentScreening:
    def __init__(
        self, provider: VideoFrameProvider | None, photos: PhotoContentScreening,
        prepare: Callable[[bytes, str], tuple[bytes, list[VideoFrame]]],
    ) -> None:
        self.provider = provider
        self.photos = photos
        self.prepare = prepare

    async def scan(self, data: bytes, mime: str) -> tuple[VideoScreeningCheckpoint, list[VideoFrameEmbedding]]:
        provider = self.provider
        if provider is None:
            raise RuntimeError("Video screening requires Voyage.")
        clip, frames = await asyncio.to_thread(self.prepare, data, mime)
        if not frames:
            raise ValueError("No video frames available for moderation.")
        clip_vector, frame_vectors, captions = await asyncio.gather(
            provider.embed_video(clip),
            provider.embed_frame_images([frame.jpeg for frame in frames]),
            self.photos.caption_embeddings(),
        )
        match = None
        embeddings = []
        for frame, vector in zip(frames, frame_vectors, strict=True):
            embeddings.append(VideoFrameEmbedding(frame.timestamp_ms, vector))
            scores = flagged_captions(vector, captions)
            if scores:
                caption_key, similarity = max(scores.items(), key=lambda item: item[1])
                if match is None or similarity > match.similarity:
                    match = VideoReviewMatch(frame.timestamp_ms, similarity, caption_key)
        return VideoScreeningCheckpoint(clip_vector, match), embeddings
