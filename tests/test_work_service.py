import asyncio
from collections.abc import Awaitable, Callable
from src.entities.dto.content_review import ContentReviewCounts, ContentReviewItem, ContentReviewStatus
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from typing import Literal
from uuid import UUID, uuid4

import httpx
import pytest
from pydantic import HttpUrl, ValidationError

from src.app.services.work_service import WorkService
from src.entities.dto.feed import FeedCardResponse, FeedPosition
from src.entities.dto.media import ImageMedia, RenderedImage
from src.entities.dto.video_screening import VideoFrameEmbedding, VideoReviewMatch, VideoScreeningCheckpoint
from src.entities.dto.works import (
    CreateWorkUploadRequest,
    GalleryWallWork,
    WorkUploadState,
    ModeratedWorkTarget,
    ModerateWorkDeletionRequest,
    UpdateWorkRequest,
    WorkLinkRequest,
    WorkResponse,
    WorkSearchResponse,
    WorkTypeResponse,
    CreateWorkTypeRequest,
    UpdateWorkTypeRequest,
    SaveWorkTypeGroupRequest,
    WorkTypeGroupResponse,
)
from src.entities.exceptions.works import (
    PhotoPublicationInProgressError,
    VideoPublicationInProgressError,
    StorageUploadError,
    UnsupportedWorkFileError,
    WorkNotFoundError,
    WorkSearchUnavailableError,
    WorkVideoPosterRequiredError,
)
from src.entities.repositories.works import StagedVideoStorage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage


class FakeWorkRepository:
    async def list_gallery_wall(self, limit: int) -> list[GalleryWallWork]:
        assert limit == 6
        return []

    async def finish_screened_photo(
        self, work_id: UUID, owner_id: UUID, token: UUID, media: ImageMedia | None, bucket: str,
        embedding: list[float], model_name: str, flags: dict[str, float],
    ) -> Literal["published", "pending_review"] | None:
        self.published = not flags
        if self.published:
            self.tag_attempts += 1
            await self.publish(work_id, owner_id)
        return "published" if self.published else "pending_review"

    async def pending_review_path(self, work_id: UUID) -> str | None:
        return None

    async def count_content_reviews(self) -> ContentReviewCounts:
        return ContentReviewCounts(pending_count=0, approved_count=0, rejected_count=0)

    async def list_content_review(
        self, status: ContentReviewStatus, limit: int, cursor: int,
    ) -> list[tuple[ContentReviewItem, str | None]]:
        raise NotImplementedError

    async def decide_content_review(
        self, work_id: UUID, actor: UUID, decision: Literal["approved", "rejected"], public_bucket: str,
        apply_media: Callable[[str, str], Awaitable[ImageMedia | None]],
    ) -> bool:
        raise NotImplementedError

    async def save_media(self, work_id: UUID, media: ImageMedia) -> None:
        self.media = media

    async def list_feed_cards(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: FeedPosition | None,
        type_code: str | None,
        owner_id: UUID | None,
    ) -> list[FeedCardResponse]:
        return []

    def __init__(self) -> None:
        self.created: tuple[UUID, UUID, str] | None = None
        self.path: str | None = None
        self.published = False
        self.photo_keys: dict[tuple[UUID, UUID], UUID] = {}
        self.claims: dict[tuple[UUID, str], UUID] = {}
        self.tag_attempts = 0
        self.video_uploads: dict[UUID, tuple[UUID, WorkUploadState]] = {}
        self.video_embeddings: dict[tuple[UUID, str, str], list[float]] = {}
        self.photo_states: dict[UUID, WorkUploadState] = {}
        self.listed_type_code: str | None = None
        self.listed_viewer_id: UUID | None = None
        self.listed_owner_id: UUID | None = None
        self.listed_liked_by_id: UUID | None = None
        self.listed_saved_by_id: UUID | None = None
        self.listed_work_id: UUID | None = None
        self.saved: bool | None = None
        self.embedding: list[float] | None = None
        self.search_embedding: list[float] | None = None
        self.search_type_code: str | None = None
        self.search_min_similarity: float | None = None
        self.search_offset: int | None = None
        self.search_limit: int | None = None
        self.search_owner_id: UUID | None = None
        self.search_results: list[WorkSearchResponse] = []
        self.unembedded: list[tuple[UUID, str]] = []
        self.updated: UpdateWorkRequest | None = None
        self.owned_path: str | None = None
        self.deleted = False
        self.moderation: tuple[ModeratedWorkTarget, UUID, str] | None = None
        self.moderation_work: ModeratedWorkTarget | None = None

    async def create_type(self, data: CreateWorkTypeRequest) -> WorkTypeResponse:
        raise AssertionError("Unexpected category creation")

    async def update_type(self, type_id: UUID, data: UpdateWorkTypeRequest, can_move: bool) -> WorkTypeResponse | None:
        raise AssertionError("Unexpected artwork category edit")

    async def list_type_groups(self) -> list[WorkTypeGroupResponse]:
        raise AssertionError("Unexpected group list")

    async def delete_type_group(self, group_id: UUID) -> None:
        raise AssertionError("Unexpected group deletion")

    async def save_type_group(self, group_id: UUID | None, data: SaveWorkTypeGroupRequest) -> WorkTypeGroupResponse:
        raise AssertionError("Unexpected group write")

    async def delete_type(self, type_id: UUID) -> bool:
        raise AssertionError("Unexpected category deletion")

    async def list_types(self, *, feed_only: bool = False) -> list[WorkTypeResponse]:
        return []

    async def create_draft(
        self,
        work_id: UUID,
        owner_id: UUID,
        data: CreateWorkUploadRequest,
        bucket: str,
        path: str,
    ) -> bool:
        if data.video_upload_key is not None:
            if work_id in self.video_uploads:
                return False
            self.video_uploads[work_id] = owner_id, WorkUploadState(path, file_size=data.file_size)
        if data.photo_upload_key is not None:
            key = (owner_id, data.photo_upload_key)
            if key in self.photo_keys:
                return False
            self.photo_keys[key] = work_id
            self.photo_states[work_id] = WorkUploadState(path, keyed_photo=True, bucket=bucket,
                                                         exhibition_id=data.exhibition_id, mime_type=data.mime_type)
        self.created = (work_id, owner_id, path)
        self.path = path
        return True

    async def find_photo_upload(self, owner_id: UUID, key: UUID) -> UUID | None:
        return self.photo_keys.get((owner_id, key))

    async def publish(self, work_id: UUID, owner_id: UUID) -> bool:
        if state := self.photo_states.get(work_id):
            self.photo_states[work_id] = WorkUploadState(state.path, published=True, keyed_photo=True)
        self.published = True
        return True

    async def claim_photo(self, work_id: UUID, stage: Literal["publish", "index"]) -> UUID | None:
        if (work_id, stage) in self.claims:
            return None
        token = uuid4()
        self.claims[work_id, stage] = token
        return token

    async def release_photo(self, work_id: UUID, stage: Literal["publish", "index"], token: UUID) -> None:
        if self.claims.get((work_id, stage)) == token:
            del self.claims[work_id, stage]

    async def finish_photo_publication(
        self, work_id: UUID, owner_id: UUID, token: UUID, media: ImageMedia | None,
    ) -> bool:
        return await self.publish(work_id, owner_id)

    async def photo_index_has_embedding(self, work_id: UUID) -> bool:
        return self.embedding is not None

    async def save_claimed_photo_embedding(
        self, work_id: UUID, token: UUID, embedding: list[float], model: str,
    ) -> bool:
        await self.save_embedding(work_id, embedding, model)
        return True

    async def tag_claimed_photo(self, work_id: UUID, token: UUID, model: str) -> bool:
        self.tag_attempts += 1
        return True

    async def pending_photo_indexes(self, limit: int) -> list[tuple[UUID, str]]:
        return [(key, state.path) for key, state in self.photo_states.items()
                if state.published and (key, "index") not in self.claims][:limit]

    async def claim_video(self, work_id: UUID, owner_id: UUID) -> UUID | None:
        return await self.claim_photo(work_id, "publish")

    async def release_video(self, work_id: UUID, token: UUID) -> None:
        await self.release_photo(work_id, "publish", token)

    async def video_checkpoint(self, work_id: UUID, token: UUID, digest: str, model: str) -> list[float] | None:
        return self.video_embeddings.get((work_id, digest, model))

    async def checkpoint_video(
        self, work_id: UUID, token: UUID, digest: str, model: str, embedding: list[float],
    ) -> bool:
        self.video_embeddings[work_id, digest, model] = embedding
        return True

    async def video_screening_checkpoint(
        self, work_id: UUID, token: UUID, digest: str, model: str,
    ) -> VideoScreeningCheckpoint | None:
        raise NotImplementedError

    async def save_video_screening(
        self, work_id: UUID, token: UUID, digest: str, model: str,
        checkpoint: VideoScreeningCheckpoint, frames: list[VideoFrameEmbedding],
    ) -> bool:
        raise NotImplementedError

    async def hold_screened_video(
        self, work_id: UUID, owner_id: UUID, token: UUID, model: str,
        checkpoint: VideoScreeningCheckpoint, bucket: str, duration_ms: int,
    ) -> bool:
        raise NotImplementedError

    async def publish_video(
        self, work_id: UUID, owner_id: UUID, media: ImageMedia,
        embedding: list[float], model_name: str, token: UUID, duration_ms: int,
        review_match: VideoReviewMatch | None = None,
    ) -> bool:
        self.saved_duration = duration_ms
        await self.save_media(work_id, media)
        await self.save_embedding(work_id, embedding, model_name)
        return await self.publish(work_id, owner_id)

    async def upload_state(self, work_id: UUID, owner_id: UUID) -> WorkUploadState | None:
        if work_id in self.video_uploads:
            owner, state = self.video_uploads[work_id]
            return WorkUploadState(state.path, self.published, file_size=state.file_size) if owner == owner_id else None
        if work_id in self.photo_states:
            return self.photo_states[work_id] if work_id in {
                value for (owner, _), value in self.photo_keys.items() if owner == owner_id
            } else None
        return WorkUploadState(self.path) if self.path is not None else None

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
    ) -> list[WorkResponse]:
        del limit, before
        self.listed_viewer_id = viewer_id
        self.listed_type_code = type_code
        self.listed_owner_id = owner_id
        self.listed_liked_by_id = liked_by_id
        self.listed_saved_by_id = saved_by_id
        self.listed_work_id = work_id
        return []

    async def set_like(self, work_id: UUID, user_id: UUID, liked: bool) -> bool:
        del work_id, user_id, liked
        return True

    async def set_save(self, work_id: UUID, user_id: UUID, saved: bool) -> bool:
        del work_id, user_id
        self.saved = saved
        return True

    async def update_metadata(
        self, work_id: UUID, actor_id: UUID, data: UpdateWorkRequest, *, pending_submission_id: UUID | None = None
    ) -> bool:
        del work_id, actor_id
        self.updated = data
        return True

    async def owned_storage_path(self, work_id: UUID, owner_id: UUID) -> str | None:
        del work_id, owner_id
        return self.owned_path

    async def published_original_path(self, work_id: UUID, owner_id: UUID) -> tuple[str, str] | None:
        path = await self.owned_storage_path(work_id, owner_id)
        return (path, "works") if path else None

    async def delete_owned(self, work_id: UUID, owner_id: UUID) -> bool:
        del work_id, owner_id
        self.deleted = True
        return True

    async def moderation_target(self, work_id: UUID) -> ModeratedWorkTarget | None:
        return (
            self.moderation_work
            if self.moderation_work and self.moderation_work.work_id == work_id
            else None
        )

    async def delete_moderated(
        self, target: ModeratedWorkTarget, moderator_id: UUID, reason: str
    ) -> bool:
        self.moderation = (target, moderator_id, reason)
        return True

    async def save_embedding(
        self, work_id: UUID, embedding: list[float], model_name: str
    ) -> None:
        del work_id, model_name
        self.embedding = embedding

    async def search_published(
        self,
        viewer_id: UUID | None,
        embedding: list[float] | None,
        limit: int,
        type_code: str | None,
        min_similarity: float,
        offset: int,
        owner_id: UUID | None = None,
        *,
        literal_query: str | None = None,
    ) -> list[WorkSearchResponse]:
        del viewer_id
        self.search_limit = limit
        self.search_literal_query = literal_query
        self.search_embedding = embedding
        self.search_type_code = type_code
        self.search_min_similarity = min_similarity
        self.search_offset = offset
        self.search_owner_id = owner_id
        return self.search_results[:limit]

    async def list_unembedded_paths(self, limit: int) -> list[tuple[UUID, str]]:
        return self.unembedded[:limit]


class FakeWorkStorage:
    async def create_signed_preview(self, path: str) -> str:
        return f"https://storage.test/{path}?token=preview"

    async def upload_original(self, path: str, data: bytes, mime: str) -> None:
        self.promoted_path = path

    async def create_original_download(self, path: str) -> str:
        return f"https://storage.test/{path}?download="

    async def download_image(self, path: str) -> bytes:
        return b""

    async def upload_variant(self, path: str, data: bytes) -> None:
        pass

    def __init__(self, exists: bool = True) -> None:
        self.exists = exists
        self.deleted_path: str | None = None

    async def create_signed_upload(self, path: str) -> tuple[str, str]:
        return f"https://storage.test/{path}?token=signed", "signed"

    async def object_exists(self, path: str) -> bool:
        del path
        return self.exists

    async def photo_object_exists(self, path: str) -> bool:
        return await self.object_exists(path)

    async def archive_public(self, path: str) -> None:
        await self.delete_object(path)

    async def delete_object(self, path: str) -> None:
        self.deleted_path = path

    def public_url(self, path: str) -> str:
        return f"https://storage.test/{path}"


class FakeEmbeddingProvider:
    model_name = "voyage-test"

    def __init__(self, fails: bool = False) -> None:
        self.fails = fails
        self.query: str | None = None

    async def embed_query(self, query: str) -> list[float]:
        self.query = query
        if self.fails:
            raise RuntimeError("provider unavailable")
        return [0.25, 0.75]

    async def embed_image(self, image_url: str) -> list[float]:
        del image_url
        if self.fails:
            raise RuntimeError("provider unavailable")
        return [0.1, 0.9]

    async def embed_video(self, validated_mp4: bytes) -> list[float]:
        assert validated_mp4
        if self.fails:
            raise RuntimeError("provider unavailable")
        return [0.1, 0.9]


def upload_request(mime_type: str = "image/png") -> CreateWorkUploadRequest:
    return CreateWorkUploadRequest(
        type_id=uuid4(),
        title="My work",
        file_name="work.png",
        mime_type=mime_type,
        file_size=1024,
        links=[
            WorkLinkRequest(
                url=HttpUrl("https://portfolio.example/artwork"), label="Portfolio"
            )
        ],
    )


def test_work_link_accepts_http_and_rejects_unsafe_schemes() -> None:
    assert str(upload_request().links[0].url) == "https://portfolio.example/artwork"

    with pytest.raises(ValidationError):
        CreateWorkUploadRequest.model_validate(
            {
                **upload_request().model_dump(),
                "links": [{"url": "javascript:alert(1)"}],
            }
        )


@pytest.mark.asyncio
async def test_prepare_upload_scopes_storage_path_to_owner() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    owner_id = uuid4()

    result = await service.prepare_upload(owner_id, upload_request())

    assert repository.created is not None
    assert result.work_id == repository.created[0]
    assert result.object_path.startswith(f"{owner_id}/")
    assert result.object_path.endswith(".png")
    assert result.upload_url.endswith("?token=signed")
    assert upload_request().links


@pytest.mark.asyncio
async def test_prepare_upload_rejects_unsupported_files() -> None:
    service = WorkService(FakeWorkRepository(), FakeWorkStorage(), "works")

    with pytest.raises(UnsupportedWorkFileError):
        await service.prepare_upload(uuid4(), upload_request("application/pdf"))


@pytest.mark.asyncio
async def test_r2_video_requires_and_signs_its_thumbnail() -> None:
    repository = FakeWorkRepository()
    staged = AsyncMock(spec=StagedVideoStorage)
    staged.create_video_upload.side_effect = ["https://r2.test/video", "https://r2.test/poster"]
    service = WorkService(repository, FakeWorkStorage(), "works", staged_videos=staged)
    owner = uuid4()
    data = upload_request("video/mp4")
    with pytest.raises(WorkVideoPosterRequiredError):
        await service.prepare_upload(owner, data)
    assert repository.created is None
    result = await service.prepare_upload(owner, data.model_copy(update={"poster_size": 512}))
    assert result.upload_format == "raw"
    assert result.object_path.startswith(f"r2-video/{owner}/")
    assert result.poster_upload_url == "https://r2.test/poster"
    staged.create_video_upload.assert_any_await(result.object_path + ".poster.jpg", "image/jpeg", 512)


@pytest.mark.asyncio
async def test_publish_requires_uploaded_object() -> None:
    repository = FakeWorkRepository()
    repository.path = f"{uuid4()}/{uuid4()}.png"
    service = WorkService(repository, FakeWorkStorage(exists=False), "works")

    with pytest.raises(WorkNotFoundError):
        await service.publish(uuid4(), uuid4())

    assert repository.published is False


@pytest.mark.asyncio
async def test_empty_public_feed_has_no_cursor() -> None:
    service = WorkService(FakeWorkRepository(), FakeWorkStorage(), "works")

    result = await service.feed(None, 20, datetime.now(UTC))

    assert result.items == []
    assert result.next_cursor is None


@pytest.mark.asyncio
async def test_get_published_scopes_lookup_to_exact_work() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    work_id = uuid4()

    with pytest.raises(WorkNotFoundError):
        await service.get_published(work_id, None)

    assert repository.listed_work_id == work_id


@pytest.mark.asyncio
async def test_public_feed_accepts_category_filter() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")

    result = await service.feed(None, 20, None, "digital-art")

    assert result.items == []
    assert repository.listed_type_code == "digital-art"


@pytest.mark.asyncio
async def test_profile_feed_scopes_posts_to_authenticated_owner() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    user_id = uuid4()

    result = await service.profile_feed(user_id, 50, None)

    assert result.items == []
    assert repository.listed_owner_id == user_id
    assert repository.listed_liked_by_id is None


@pytest.mark.asyncio
async def test_public_profile_feed_uses_profile_owner_and_current_viewer() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    profile_user_id = uuid4()
    viewer_user_id = uuid4()

    result = await service.public_profile_feed(
        profile_user_id, viewer_user_id, 50, None
    )

    assert result.items == []
    assert repository.listed_owner_id == profile_user_id
    assert repository.listed_viewer_id == viewer_user_id


@pytest.mark.asyncio
async def test_profile_likes_scope_uses_authenticated_user() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    user_id = uuid4()

    result = await service.profile_feed(user_id, 50, None, liked=True)

    assert result.items == []
    assert repository.listed_owner_id is None
    assert repository.listed_liked_by_id == user_id


@pytest.mark.asyncio
async def test_profile_saves_scope_uses_authenticated_user() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    user_id = uuid4()

    result = await service.profile_feed(user_id, 50, None, saved=True)

    assert result.items == []
    assert repository.listed_owner_id is None
    assert repository.listed_liked_by_id is None
    assert repository.listed_saved_by_id == user_id


@pytest.mark.asyncio
async def test_save_delegates_authenticated_user_scope() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")

    await service.save(uuid4(), uuid4(), True)

    assert repository.saved is True


@pytest.mark.asyncio
async def test_owner_can_update_metadata_without_an_image_field() -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    request = UpdateWorkRequest(
        type_id=uuid4(),
        title="Updated title",
        description="Updated description",
        links=[],
    )

    await service.update(uuid4(), uuid4(), request)

    assert repository.updated == request
    assert "image" not in UpdateWorkRequest.model_json_schema()["properties"]


@pytest.mark.asyncio
async def test_delete_removes_storage_before_cascading_database_delete() -> None:
    events: list[str] = []

    class OrderedRepository(FakeWorkRepository):
        async def delete_owned(self, work_id: UUID, owner_id: UUID) -> bool:
            events.append("database")
            return await super().delete_owned(work_id, owner_id)

    class OrderedStorage(FakeWorkStorage):
        async def delete_object(self, path: str) -> None:
            events.append("storage")
            await super().delete_object(path)

    repository = OrderedRepository()
    repository.owned_path = "owner/work.png"
    storage = OrderedStorage()
    service = WorkService(repository, storage, "works")

    await service.delete(uuid4(), uuid4())

    assert events == ["storage", "database"]
    assert storage.deleted_path == "owner/work.png"
    assert repository.deleted is True


@pytest.mark.asyncio
async def test_delete_rejects_non_owner_without_touching_storage() -> None:
    repository = FakeWorkRepository()
    storage = FakeWorkStorage()
    service = WorkService(repository, storage, "works")

    with pytest.raises(WorkNotFoundError):
        await service.delete(uuid4(), uuid4())

    assert storage.deleted_path is None
    assert repository.deleted is False


@pytest.mark.asyncio
async def test_moderator_delete_requires_reason_and_records_actor_before_database_delete() -> (
    None
):
    repository = FakeWorkRepository()
    work_id, owner_id, moderator_id, type_id = uuid4(), uuid4(), uuid4(), uuid4()
    repository.moderation_work = ModeratedWorkTarget(
        work_id=work_id,
        owner_user_id=owner_id,
        type_id=type_id,
        title="Moderated work",
        description="Policy violation",
        storage_bucket="works",
        storage_path=f"{owner_id}/{work_id}.png",
        mime_type="image/png",
    )
    storage = FakeWorkStorage()
    service = WorkService(repository, storage, "works")
    request = ModerateWorkDeletionRequest(reason="  Violates   publication policy. ")

    await service.delete_as_moderator(work_id, moderator_id, request)

    assert storage.deleted_path == repository.moderation_work.storage_path
    assert repository.moderation == (
        repository.moderation_work,
        moderator_id,
        "Violates publication policy.",
    )


def test_moderator_deletion_reason_is_required_and_bounded() -> None:
    with pytest.raises(ValidationError):
        ModerateWorkDeletionRequest(reason=" x ")
    with pytest.raises(ValidationError):
        ModerateWorkDeletionRequest(reason="x" * 256)
    assert ModerateWorkDeletionRequest(reason="abc").reason == "abc"
    assert ModerateWorkDeletionRequest(reason="x" * 255).reason == "x" * 255


@pytest.mark.asyncio
async def test_search_normalizes_query_and_uses_multimodal_embedding() -> None:
    repository = FakeWorkRepository()
    provider = FakeEmbeddingProvider()
    service = WorkService(repository, FakeWorkStorage(), "works", provider, 0.31)

    result = await service.search("  moon   at night ", None, 20, "photography")

    assert result.items == []
    assert provider.query == "moon at night"
    assert repository.search_embedding == [0.25, 0.75]
    assert repository.search_type_code == "photography"
    assert repository.search_min_similarity == 0.31
    assert repository.search_offset == 0
    assert repository.search_limit == 21
    assert result.next_cursor is None


@pytest.mark.asyncio
@pytest.mark.parametrize("query", [" a ", "ab", "\u0641", "\u0641\u0646"])
async def test_short_search_matches_literal_text_without_embedding_service(query: str) -> None:
    repository = FakeWorkRepository()
    service = WorkService(repository, FakeWorkStorage(), "works")
    owner_id = uuid4()

    result = await service.search(query, None, 20, "group:example", 40, owner_id)

    assert result.items == []
    assert repository.search_literal_query == query.strip()
    assert repository.search_embedding is None
    assert repository.search_type_code == "group:example"
    assert repository.search_owner_id == owner_id
    assert repository.search_limit == 21
    assert repository.search_offset == 40


@pytest.mark.asyncio
async def test_search_can_be_scoped_to_a_selected_account() -> None:
    repository = FakeWorkRepository()
    owner_id = uuid4()
    service = WorkService(
        repository, FakeWorkStorage(), "works", FakeEmbeddingProvider()
    )

    await service.search("black cat", None, 20, owner_id=owner_id)

    assert repository.search_owner_id == owner_id


@pytest.mark.asyncio
async def test_feed_can_list_all_works_for_a_selected_account() -> None:
    repository = FakeWorkRepository()
    owner_id = uuid4()
    service = WorkService(repository, FakeWorkStorage(), "works")

    await service.feed(None, 20, None, owner_id=owner_id)

    assert repository.listed_owner_id == owner_id


@pytest.mark.asyncio
async def test_search_returns_a_continuation_cursor_and_continuous_ranks() -> None:
    repository = FakeWorkRepository()
    repository.search_results = [
        WorkSearchResponse(
            work_id=uuid4(),
            owner_user_id=uuid4(),
            artist_name="InkFig artist",
            type_id=uuid4(),
            type_name_en="Photography",
            type_name_ar="Photography",
            title=f"Work {rank}",
            description="",
            links=[],
            image_url=f"https://storage.test/{rank}.jpg",
            mime_type="image/jpeg",
            like_count=0,
            created_at=datetime.now(UTC),
            search_rank=rank,
            similarity_score=0.9 - (rank / 100),
        )
        for rank in range(21, 24)
    ]
    service = WorkService(
        repository, FakeWorkStorage(), "works", FakeEmbeddingProvider()
    )

    result = await service.search("moon", None, 2, cursor=20)

    assert [item.search_rank for item in result.items] == [21, 22]
    assert result.next_cursor == 22
    assert repository.search_limit == 3
    assert repository.search_offset == 20


def test_work_response_accepts_search_ranking_metadata() -> None:
    response = WorkSearchResponse(
        work_id=uuid4(),
        owner_user_id=uuid4(),
        artist_name="InkFig artist",
        type_id=uuid4(),
        type_name_en="Photography",
        type_name_ar="Photography",
        title="Moon",
        description="",
        links=[],
        image_url="https://storage.test/moon.jpg",
        mime_type="image/jpeg",
        like_count=0,
        created_at=datetime.now(UTC),
        search_rank=1,
        similarity_score=0.91,
    )

    assert response.search_rank == 1
    assert response.similarity_score == 0.91


@pytest.mark.asyncio
async def test_search_backfills_existing_published_artworks() -> None:
    repository = FakeWorkRepository()
    work_id = uuid4()
    repository.unembedded = [(work_id, f"owner/{work_id}.png")]
    provider = FakeEmbeddingProvider()
    service = WorkService(repository, FakeWorkStorage(), "works", provider)

    await service.search("moon", None, 20)

    assert repository.embedding == [0.1, 0.9]


@pytest.mark.asyncio
async def test_search_reports_unavailable_when_voyage_is_not_configured() -> None:
    service = WorkService(FakeWorkRepository(), FakeWorkStorage(), "works")

    with pytest.raises(WorkSearchUnavailableError):
        await service.search("moon", None, 20)


@pytest.mark.asyncio
async def test_publish_succeeds_when_embedding_provider_is_temporarily_down() -> None:
    repository = FakeWorkRepository()
    repository.path = f"{uuid4()}/{uuid4()}.png"
    service = WorkService(
        repository, FakeWorkStorage(), "works", FakeEmbeddingProvider(fails=True)
    )

    await service.publish(uuid4(), uuid4())

    assert repository.published is True
    assert repository.embedding is None


class PaginatedFeedRepository(FakeWorkRepository):
    def __init__(self, items: list[FeedCardResponse]) -> None:
        super().__init__()
        self.items = items
        self.feed_calls = 0

    async def list_feed_cards(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: FeedPosition | None,
        type_code: str | None,
        owner_id: UUID | None,
    ) -> list[FeedCardResponse]:
        self.feed_calls += 1
        self.listed_viewer_id = viewer_id
        self.listed_type_code = type_code
        self.listed_owner_id = owner_id
        items = sorted(
            self.items, key=lambda item: (item.created_at, item.work_id), reverse=True
        )
        if before is not None:
            items = [
                item
                for item in items
                if (item.created_at, item.work_id) < (before.created_at, before.work_id)
            ]
        return items[:limit]


def feed_card(number: int) -> FeedCardResponse:
    return FeedCardResponse(
        work_id=UUID(int=number),
        owner_user_id=UUID(int=100),
        artist_name="Artist",
        type_id=UUID(int=200),
        type_name_en="Art",
        type_name_ar="Art",
        title=f"Work {number}",
        image_url=f"https://storage.test/{number}.png",
        mime_type="image/png",
        like_count=0,
        liked_by_me=False,
        saved_by_me=False,
        created_at=datetime(2026, 10, 11, tzinfo=UTC),
    )


@pytest.mark.asyncio
async def test_infinite_feed_has_no_gaps_with_identical_timestamps_and_new_insert() -> (
    None
):
    repository = PaginatedFeedRepository([feed_card(i) for i in range(1, 8)])
    service = WorkService(repository, FakeWorkStorage(), "works")
    first = await service.infinite_feed(None, 2)
    assert [item.work_id.int for item in first.items] == [7, 6]
    assert first.has_next_page and first.next_cursor
    repository.items.append(feed_card(8))
    ids = [item.work_id for item in first.items]
    cursor: str | None = first.next_cursor
    while cursor:
        page = await service.infinite_feed(None, 2, cursor)
        ids.extend(item.work_id for item in page.items)
        assert page.has_next_page == (page.next_cursor is not None)
        cursor = page.next_cursor
    assert [item.int for item in ids] == list(range(7, 0, -1))
    assert len(ids) == len(set(ids))


@pytest.mark.asyncio
async def test_infinite_feed_continues_after_cursor_item_is_deleted() -> None:
    repository = PaginatedFeedRepository([feed_card(i) for i in range(1, 6)])
    service = WorkService(repository, FakeWorkStorage(), "works")
    first = await service.infinite_feed(None, 2)
    repository.items = [item for item in repository.items if item.work_id.int != 4]
    next_page = await service.infinite_feed(None, 3, first.next_cursor)
    assert [item.work_id.int for item in next_page.items] == [3, 2, 1]
    assert not next_page.has_next_page
    assert next_page.next_cursor is None


@pytest.mark.asyncio
async def test_infinite_feed_scopes_cursor_and_preserves_viewer() -> None:
    from src.app.services.feed_cursor import InvalidFeedCursorError

    repository = PaginatedFeedRepository([feed_card(i) for i in range(1, 4)])
    service = WorkService(repository, FakeWorkStorage(), "works")
    viewer, owner = uuid4(), uuid4()
    first = await service.infinite_feed(
        viewer, 1, type_code="digital-art", owner_id=owner
    )
    assert repository.listed_viewer_id == viewer
    assert repository.listed_owner_id == owner
    assert repository.listed_type_code == "digital-art"
    with pytest.raises(InvalidFeedCursorError):
        await service.infinite_feed(viewer, 1, first.next_cursor, "video", owner)
    assert repository.feed_calls == 1


def test_infinite_feed_http_contract_and_invalid_requests() -> None:
    from fastapi.testclient import TestClient

    from src.interface.dependencies.authentication import get_optional_user
    from src.interface.dependencies.works import get_work_service
    from src.main import create_app

    repository = PaginatedFeedRepository([feed_card(1), feed_card(2)])
    service = WorkService(repository, FakeWorkStorage(), "works")
    app = create_app()
    app.dependency_overrides[get_optional_user] = lambda: None
    app.dependency_overrides[get_work_service] = lambda: service
    client = TestClient(app)
    first = client.get("/api/v1/feed", params={"limit": 1})
    assert first.status_code == 200
    assert first.headers["cache-control"] == "private, no-store"
    assert first.headers["vary"] == "Cookie, Authorization"
    payload = first.json()
    assert payload["hasNextPage"] is True
    assert payload["nextCursor"]
    assert "description" not in payload["items"][0]
    assert "links" not in payload["items"][0]
    last = client.get(
        "/api/v1/feed", params={"limit": 1, "cursor": payload["nextCursor"]}
    )
    assert last.status_code == 200
    assert last.json()["hasNextPage"] is False
    assert last.json()["nextCursor"] is None
    for cursor in ["", "%%%", "x" * 513, "null", "é"]:
        assert client.get("/api/v1/feed", params={"cursor": cursor}).status_code == 400
    invalid_limits: list[int | str] = [0, 51, -1, "abc"]
    for limit in invalid_limits:
        assert client.get("/api/v1/feed", params={"limit": limit}).status_code == 422

def test_requested_artwork_input_limits() -> None:
    payload = {
        "type_id": uuid4(),
        "title": "abc",
        "description": "x" * 1000,
        "links": [{"label": "x" * 20, "url": f"https://example.com/{i}"} for i in range(5)],
        "file_name": "art.png",
        "file_size": 100,
        "mime_type": "image/png",
    }
    for model in (CreateWorkUploadRequest, UpdateWorkRequest):
        model.model_validate(payload)
        for invalid in (
            {"title": "ab"}, {"title": " a "}, {"title": "t" * 61},
            {"description": "x" * 1001},
            {"links": [{"label": "x" * 21, "url": "https://example.com"}]},
            {"links": [{"url": f"https://example.com/{i}"} for i in range(6)]},
        ):
            with pytest.raises(ValidationError):
                model.model_validate({**payload, **invalid})


@pytest.mark.asyncio
@pytest.mark.parametrize("for_exhibition", [False, True])
async def test_photo_retry_reuses_owner_draft_and_reconciles_storage(for_exhibition: bool) -> None:
    repository = FakeWorkRepository()
    storage = FakeWorkStorage(exists=False)
    screening = AsyncMock()
    screening.scan.return_value = ([0.2], {}, None)
    service = WorkService(repository, FakeWorkStorage() if for_exhibition else storage, "works",
                          review_storage=storage if for_exhibition else None,
                          photo_screening=screening if for_exhibition else None)
    owner = uuid4()
    request = upload_request().model_copy(update={
        "photo_upload_key": uuid4(), "exhibition_id": uuid4() if for_exhibition else None,
    })
    first = await service.prepare_upload(owner, request)
    retry = await service.prepare_upload(owner, request)
    assert retry.work_id == first.work_id
    assert retry.upload_url == first.upload_url
    assert retry.photo_state is None
    assert len(repository.photo_keys) == 1

    recovery = request.model_copy(update={"photo_draft_id": first.work_id})
    with pytest.raises(WorkNotFoundError):
        await service.prepare_upload(uuid4(), recovery)
    with pytest.raises(WorkNotFoundError):
        await service.prepare_upload(owner, request.model_copy(update={"photo_draft_id": uuid4()}))

    storage.exists = True
    retry = await service.prepare_upload(owner, recovery)
    assert retry.work_id == first.work_id
    assert retry.photo_state == "uploaded"
    assert retry.upload_url == ""
    await service.publish(first.work_id, owner)
    storage.exists = False
    await service.publish(first.work_id, owner)
    assert (await service.prepare_upload(owner, request)).photo_state == "published"

    other_owner = await service.prepare_upload(uuid4(), request)
    assert other_owner.work_id != first.work_id
    assert other_owner.photo_state is None


@pytest.mark.asyncio
@pytest.mark.parametrize("exhibition", [False, True])
async def test_keyed_photo_claim_prevents_overlapping_processing(exhibition: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    repository = FakeWorkRepository()
    storage = FakeWorkStorage()
    media = AsyncMock()
    entered, finish = asyncio.Event(), asyncio.Event()

    async def prepare(path: str) -> ImageMedia:
        entered.set()
        await finish.wait()
        return ImageMedia(url="https://storage.test/photo", width=400, height=500,
                          dominantColor="#ffffff", sizes=[])

    media.prepare.side_effect = prepare
    provider = FakeEmbeddingProvider()
    embed = AsyncMock(return_value=[0.2])
    monkeypatch.setattr(provider, "embed_image", embed)
    screening = AsyncMock()
    rendered = RenderedImage(400, 500, "#ffffff", [])
    screening.scan.return_value = ([0.2], {}, rendered)
    async def prepare_private(path: str, image: RenderedImage) -> ImageMedia:
        return await prepare(path)
    media.store_rendered.side_effect = prepare_private
    service = WorkService(repository, FakeWorkStorage() if exhibition else storage, "works",
                          embedding_provider=provider, media_processor=media, private_processor=media,
                          review_storage=storage if exhibition else None,
                          photo_screening=screening if exhibition else None)
    owner = uuid4()
    draft = await service.prepare_upload(owner, upload_request().model_copy(update={
        "photo_upload_key": uuid4(), "exhibition_id": uuid4() if exhibition else None,
    }))
    first = asyncio.create_task(service.publish(draft.work_id, owner))
    await asyncio.wait_for(entered.wait(), timeout=5)
    try:
        with pytest.raises(PhotoPublicationInProgressError):
            await service.publish(draft.work_id, owner)
        with pytest.raises(WorkNotFoundError):
            await service.publish(draft.work_id, uuid4())
    finally:
        finish.set()
        await first
    await service.publish(draft.work_id, owner)
    if exhibition:
        media.store_rendered.assert_awaited_once_with(draft.object_path, rendered)
        assert screening.scan.await_args.args[1] is media
        screening.scan.assert_awaited_once()
        embed.assert_not_awaited()
    else:
        media.prepare.assert_awaited_once()
        embed.assert_awaited_once()
    assert repository.tag_attempts == 1


@pytest.mark.asyncio
async def test_photo_backfill_waits_for_existing_claim_and_reuses_saved_vector(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = FakeWorkRepository()
    provider = FakeEmbeddingProvider()
    entered, finish = asyncio.Event(), asyncio.Event()
    async def embed(path: str) -> list[float]:
        entered.set()
        await finish.wait()
        return [0.2]

    embed_call = AsyncMock(side_effect=embed)
    monkeypatch.setattr(provider, "embed_image", embed_call)
    tags = AsyncMock(side_effect=[RuntimeError("Temporary tagging failure"), True])
    monkeypatch.setattr(repository, "tag_claimed_photo", tags)
    service = WorkService(repository, FakeWorkStorage(), "works", embedding_provider=provider)
    owner = uuid4()
    draft = await service.prepare_upload(owner, upload_request().model_copy(update={"photo_upload_key": uuid4()}))
    first = asyncio.create_task(service.publish(draft.work_id, owner))
    await entered.wait()
    try:
        await service.search("painting", owner, 5)
        embed_call.assert_awaited_once()
        tags.assert_not_awaited()
    finally:
        finish.set()
        await first
    # Simulate eligibility after the failed indexing lease expires.
    del repository.claims[draft.work_id, "index"]
    await service.search("painting", owner, 5)
    embed_call.assert_awaited_once()
    assert tags.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(("status", "body", "exists"), [
    (200, {"id": "fixture"}, True),
    (404, {"code": "NoSuchKey"}, False),
    (400, {"message": "Object not found"}, False),
    (404, {"code": "NoSuchBucket"}, None),
    (403, {"code": "AccessDenied"}, None),
    (503, {}, None),
])
async def test_photo_storage_distinguishes_missing_from_unavailable(
    status: int, body: dict[str, str], exists: bool | None, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/storage/v1/object/info/works/owner/photo.png"
        return httpx.Response(status, json=body)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **_: client)
    storage = SupabaseWorkStorage("https://storage.test", "fixture-secret", "works")
    if exists is None:
        with pytest.raises(StorageUploadError):
            await storage.photo_object_exists("owner/photo.png")
    else:
        assert await storage.photo_object_exists("owner/photo.png") is exists


@pytest.mark.asyncio
async def test_video_retry_reuses_draft_and_only_signs_missing_cover() -> None:
    repository = FakeWorkRepository()
    staged = AsyncMock(spec=StagedVideoStorage)
    staged.create_video_upload.side_effect = ["https://r2.test/video", "https://r2.test/cover", "https://r2.test/new-cover"]
    staged.video_object_exists.side_effect = [True, False]
    service = WorkService(repository, FakeWorkStorage(), "works", staged_videos=staged)
    request = upload_request("video/mp4").model_copy(update={"video_upload_key": uuid4(), "poster_size": 200})
    owner = uuid4()
    first = await service.prepare_upload(owner, request)
    retry = await service.prepare_upload(owner, request)
    assert retry.work_id == first.work_id
    assert len(repository.video_uploads) == 1
    assert retry.upload_url == ""
    assert retry.poster_upload_url == "https://r2.test/new-cover"
    assert staged.create_video_upload.await_count == 3
    repository.published = True
    assert (await service.prepare_upload(owner, request)).video_state == "published"
    assert staged.video_object_exists.await_count == 2


@pytest.mark.asyncio
async def test_video_publication_claim_and_checkpoint_survive_storage_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = FakeWorkRepository()
    storage = FakeWorkStorage()
    monkeypatch.setattr(storage, "download_image", AsyncMock(return_value=b"video footage"))
    staged = AsyncMock(spec=StagedVideoStorage)
    staged.create_video_upload.return_value = "https://r2.test/media"
    media = ImageMedia(url="https://r2.test/cover", width=1280, height=720,
                       dominantColor="#ffffff", sizes=[])
    staged.publish_video_media.side_effect = [StorageUploadError(), media]
    provider = FakeEmbeddingProvider()
    entered, resume = asyncio.Event(), asyncio.Event()

    async def embed(_: bytes) -> list[float]:
        entered.set()
        await resume.wait()
        return [0.2]

    embed_call = AsyncMock(side_effect=embed)
    monkeypatch.setattr(provider, "embed_video", embed_call, raising=False)
    process = AsyncMock()
    # PyAV is synchronous work submitted to a thread.
    def processor(data: bytes, mime: str) -> bytes:
        return b"sample"

    service = WorkService(repository, storage, "works", embedding_provider=provider,
                          staged_videos=staged, video_processor=processor, poster_processor=process,
                          duration_reader=lambda *_: 4321)
    owner = uuid4()
    request = upload_request("video/mp4").model_copy(update={"video_upload_key": uuid4(), "poster_size": 200})
    draft = await service.prepare_upload(owner, request)
    first = asyncio.create_task(service.publish(draft.work_id, owner))
    await entered.wait()
    try:
        with pytest.raises(VideoPublicationInProgressError):
            await service.publish(draft.work_id, owner)
    finally:
        resume.set()
        with pytest.raises(StorageUploadError):
            await first
    assert not repository.published
    await service.publish(draft.work_id, owner)
    assert repository.published
    embed_call.assert_awaited_once()
    assert staged.publish_video_media.await_count == 2
    assert repository.saved_duration == 4321

@pytest.mark.asyncio
async def test_pending_content_review_count_returns_private_summary() -> None:
    from fastapi import Response
    from src.interface.api.routes.works import pending_content_review_count

    service = AsyncMock(spec=WorkService)
    counts = ContentReviewCounts(pending_count=31, approved_count=15, rejected_count=0)
    service.count_content_reviews.return_value = counts
    response = Response()
    summary = await pending_content_review_count(response, service, uuid4())
    assert summary.model_dump() == {"pending_count": 31, "approved_count": 15, "rejected_count": 0}
    assert response.headers["Cache-Control"] == "private, no-store"
    service.count_content_reviews.assert_awaited_once_with()
