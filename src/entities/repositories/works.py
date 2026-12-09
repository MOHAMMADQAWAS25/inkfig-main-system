from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.entities.dto.feed import FeedCardResponse, FeedPosition
from src.entities.dto.media import ImageMedia
from src.entities.dto.works import (
    CreateWorkUploadRequest,
    WorkUploadState,
    ModeratedWorkTarget,
    UpdateWorkRequest,
    WorkResponse,
    WorkSearchResponse,
    WorkTypeResponse,
)


class WorkRepository(Protocol):
    async def save_media(self, work_id: UUID, media: ImageMedia) -> None: ...
    async def list_feed_cards(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: FeedPosition | None,
        type_code: str | None,
        owner_id: UUID | None,
    ) -> list[FeedCardResponse]: ...
    async def list_types(self) -> list[WorkTypeResponse]: ...
    async def create_draft(
        self,
        work_id: UUID,
        owner_id: UUID,
        data: CreateWorkUploadRequest,
        bucket: str,
        path: str,
    ) -> None: ...
    async def publish(self, work_id: UUID, owner_id: UUID) -> bool: ...
    async def publish_video(
        self, work_id: UUID, owner_id: UUID, media: ImageMedia,
        embedding: list[float], model_name: str,
    ) -> bool: ...
    async def upload_state(self, work_id: UUID, owner_id: UUID) -> WorkUploadState | None: ...
    async def list_published(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: datetime | None,
        type_code: str | None,
        owner_id: UUID | None = None,
        liked_by_id: UUID | None = None,
        saved_by_id: UUID | None = None,
        work_id: UUID | None = None,
        exhibition_id: UUID | None = None,
        *,
        submission_id: UUID | None = None,
        submission_owner: UUID | None = None,
    ) -> list[WorkResponse]: ...
    async def set_like(self, work_id: UUID, user_id: UUID, liked: bool) -> bool: ...
    async def set_save(self, work_id: UUID, user_id: UUID, saved: bool) -> bool: ...
    async def update_owned(
        self, work_id: UUID, owner_id: UUID, data: UpdateWorkRequest
    ) -> bool: ...
    async def owned_storage_path(self, work_id: UUID, owner_id: UUID) -> str | None: ...
    async def published_original_path(self, work_id: UUID, owner_id: UUID) -> str | None: ...
    async def delete_owned(self, work_id: UUID, owner_id: UUID) -> bool: ...
    async def moderation_target(self, work_id: UUID) -> ModeratedWorkTarget | None: ...
    async def delete_moderated(
        self, target: ModeratedWorkTarget, moderator_id: UUID, reason: str
    ) -> bool: ...
    async def save_embedding(
        self, work_id: UUID, embedding: list[float], model_name: str
    ) -> None: ...
    async def search_published(
        self,
        viewer_id: UUID | None,
        embedding: list[float],
        limit: int,
        type_code: str | None,
        min_similarity: float,
        offset: int,
        owner_id: UUID | None = None,
    ) -> list[WorkSearchResponse]: ...
    async def list_unembedded_paths(self, limit: int) -> list[tuple[UUID, str]]: ...


class WorkStorage(Protocol):
    async def create_original_download(self, path: str) -> str: ...
    async def download_image(self, path: str) -> bytes: ...
    async def upload_variant(self, path: str, data: bytes) -> None: ...
    async def create_signed_upload(self, path: str) -> tuple[str, str]: ...
    async def object_exists(self, path: str) -> bool: ...
    async def delete_object(self, path: str) -> None: ...
    def public_url(self, path: str) -> str: ...


class StagedVideoStorage(Protocol):
    async def create_video_upload(self, path: str, mime: str, size: int) -> str: ...
    async def publish_video_media(self, path: str, video: bytes, mime: str) -> ImageMedia: ...


class WorkMediaProcessor(Protocol):
    async def prepare(self, path: str) -> ImageMedia: ...

    async def validate_exhibition_logo(self, path: str) -> None: ...


class WorkEmbeddingProvider(Protocol):
    model_name: str

    async def embed_query(self, query: str) -> list[float]: ...
    async def embed_image(self, image_url: str) -> list[float]: ...
    async def embed_video(self, validated_mp4: bytes) -> list[float]: ...
