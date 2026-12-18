import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from hashlib import sha256
from typing import ClassVar, Literal
from src.entities.dto.exhibitions import ExhibitionError
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from src.app.services.feed_cursor import (
    decode_feed_cursor,
    encode_feed_cursor,
    feed_scope,
)
from src.app.services.personalized_feed import CURSOR_PREFIX, PersonalizedHomeFeed
from src.app.services.media_processing import parallel, timed
from src.app.services.photo_content_screening import PhotoContentScreening
from src.app.services.video_content_screening import VideoContentScreening
from src.entities.dto.video_screening import VideoReviewMatch, VideoScreeningCheckpoint
from src.app.services.work_tag_service import WorkTagService
from src.entities.dto.content_review import CONTENT_REVIEW_BUCKET, ContentReviewCounts, ContentReviewItem, ContentReviewPage, ContentReviewStatus
from src.entities.dto.media import ImageMedia, VideoPoster
from src.entities.dto.feed import FeedPosition, InfiniteFeedResponse
from src.entities.dto.works import (
    CreateWorkUploadRequest,
    ModerateWorkDeletionRequest,
    GalleryWallWork,
    UpdateWorkRequest,
    WorkFeedResponse,
    WorkResponse,
    WorkSearchFeedResponse,
    WorkTypeResponse,
    CreateWorkTypeRequest,
    UpdateWorkTypeRequest,
    SaveWorkTypeGroupRequest,
    WorkTypeGroupResponse,
    WorkUploadResponse,
    WorkUploadState,
)
from src.entities.exceptions.works import (
    PhotoPublicationInProgressError,
    VideoPublicationInProgressError,
    StorageUploadError,
    StorageDeleteError,
    UnsupportedWorkFileError,
    WorkNotFoundError,
    WorkImageTooSmallError,
    WorkSearchUnavailableError,
    WorkVideoIndexUnavailableError,
    WorkVideoPosterRequiredError,
    InvalidWorkVideoError,
)
from src.entities.repositories.works import (
    ReviewVideoStorage,
    StagedVideoStorage,
    WorkEmbeddingProvider,
    WorkMediaProcessor,
    WorkRepository,
    WorkStorage,
)
from src.entities.work_image_rules import validate_work_image_dimensions
from src.entities.work_video_rules import (
    MAX_VIDEO_BYTES, R2_PUBLISHED_BUCKET, R2_STAGING_BUCKET, R2_VIDEO_PREFIX, VIDEO_EXTENSIONS, is_video_path, poster_path,
)


class WorkService:
    ALLOWED: ClassVar[dict[str, str]] = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }

    def __init__(
        self,
        repository: WorkRepository,
        storage: WorkStorage,
        bucket: str,
        embedding_provider: WorkEmbeddingProvider | None = None,
        min_similarity: float = 0.20,
        media_processor: WorkMediaProcessor | None = None,
        tag_service: WorkTagService | None = None,
        personalized_feed: PersonalizedHomeFeed | None = None,
        video_processor: Callable[[bytes, str], bytes] | None = None,
        poster_processor: WorkMediaProcessor | None = None,
        staged_videos: StagedVideoStorage | None = None,
        photo_screening: PhotoContentScreening | None = None,
        review_storage: WorkStorage | None = None,
        video_screening: VideoContentScreening | None = None,
        review_videos: ReviewVideoStorage | None = None,
        thumbnail_renderer: Callable[[bytes], bytes] | None = None,
        duration_reader: Callable[[bytes, str], int] | None = None,
        private_exhibitions: bool = True,
        background_index_repair: bool = False,
        video_processing_seconds: int = 24,
        private_processor: WorkMediaProcessor | None = None,
    ) -> None:
        self._repository, self._storage, self._bucket = repository, storage, bucket
        self._embedding_provider = embedding_provider
        self._min_similarity = min_similarity
        self._media_processor = media_processor
        self._private_exhibitions = private_exhibitions
        self._background_index_repair = background_index_repair
        self._video_processing_seconds = video_processing_seconds
        self._private_processor = private_processor
        self._tag_service = tag_service
        self._personalized_feed = personalized_feed
        self._video_processor = video_processor
        self._duration_reader = duration_reader
        self._poster_processor = poster_processor
        self._staged_videos = staged_videos
        self._photo_screening, self._review_storage = photo_screening, review_storage
        self._video_screening, self._review_videos = video_screening, review_videos
        self._thumbnail_renderer = thumbnail_renderer

    async def list_types(self, *, feed_only: bool = False) -> list[WorkTypeResponse]:
        return await self._repository.list_types(feed_only=feed_only)

    async def create_type(self, data: CreateWorkTypeRequest) -> WorkTypeResponse:
        return await self._repository.create_type(data)

    async def update_type(self, type_id: UUID, data: UpdateWorkTypeRequest, can_move: bool) -> WorkTypeResponse | None:
        return await self._repository.update_type(type_id, data, can_move)

    async def list_type_groups(self) -> list[WorkTypeGroupResponse]:
        return await self._repository.list_type_groups()

    async def delete_type_group(self, group_id: UUID) -> None:
        await self._repository.delete_type_group(group_id)

    async def save_type_group(self, group_id: UUID | None, data: SaveWorkTypeGroupRequest) -> WorkTypeGroupResponse:
        return await self._repository.save_type_group(group_id, data)

    async def delete_type(self, type_id: UUID) -> bool:
        return await self._repository.delete_type(type_id)

    async def submission_preview(
        self, exhibition_id: UUID, submission_id: UUID, viewer: UUID, *, owner_only: bool
    ) -> WorkResponse:
        items = await self._repository.list_published(
            viewer, 1, None, None, exhibition_id=exhibition_id, submission_id=submission_id,
            submission_owner=viewer if owner_only else None,
        )
        if not items:
            raise WorkNotFoundError
        return items[0]

    async def original_download(self, work_id: UUID, owner_id: UUID) -> str:
        source = await self._repository.published_original_path(work_id, owner_id)
        if source is None:
            raise WorkNotFoundError
        path, bucket = source
        if bucket == CONTENT_REVIEW_BUCKET:
            if self._review_storage is None:
                raise StorageUploadError
            return await self._review_storage.create_original_download(path)
        if bucket == R2_STAGING_BUCKET:
            if self._staged_videos is None:
                raise StorageUploadError
            return self._staged_videos.original_url(path)
        return await self._storage.create_original_download(path)

    async def infinite_feed(
        self,
        viewer_id: UUID | None,
        limit: int = 20,
        cursor: str | None = None,
        type_code: str | None = None,
        owner_id: UUID | None = None,
    ) -> InfiniteFeedResponse:
        if not 1 <= limit <= 50:
            raise ValueError("Feed limit must be between 1 and 50.")
        is_personal_cursor = cursor is not None and cursor.startswith(CURSOR_PREFIX)
        if (viewer_id is not None and owner_id is None and self._personalized_feed is not None
                and (cursor is None or is_personal_cursor)):
            personalized = await self._personalized_feed.page(viewer_id, type_code, limit, cursor)
            if personalized is not None:
                return personalized
        scope = feed_scope(type_code, owner_id)
        before = decode_feed_cursor(cursor, scope) if cursor is not None else None
        rows = await self._repository.list_feed_cards(
            viewer_id, limit + 1, before, type_code, owner_id
        )
        items = rows[:limit]
        has_next_page = len(rows) > limit
        next_cursor = None
        if has_next_page:
            last = items[-1]
            next_cursor = encode_feed_cursor(
                FeedPosition(last.created_at, last.work_id), scope
            )
        return InfiniteFeedResponse(
            items=items, next_cursor=next_cursor, has_next_page=has_next_page
        )

    async def prepare_upload(
        self, user_id: UUID, data: CreateWorkUploadRequest
    ) -> WorkUploadResponse:
        video_extension = VIDEO_EXTENSIONS.get(data.mime_type)
        if data.video_upload_key is not None and (not video_extension or data.photo_upload_key is not None):
            raise UnsupportedWorkFileError
        if video_extension and data.photo_upload_key is not None:
            raise UnsupportedWorkFileError
        if video_extension and data.file_size > MAX_VIDEO_BYTES:
            raise InvalidWorkVideoError(f"declared_file_size_over_limit bytes={data.file_size} max_bytes={MAX_VIDEO_BYTES}")
        extension = video_extension or self.ALLOWED.get(data.mime_type)
        if extension is None:
            raise UnsupportedWorkFileError
        if data.photo_draft_id is not None and data.photo_upload_key is not None:
            return await self._recover_photo_upload(user_id, data.photo_upload_key, data.photo_draft_id,
                                                    data.exhibition_id, data.resubmitted_from_id)
        video_key = data.video_upload_key
        if video_key is not None and data.poster_size is None:
            raise WorkVideoPosterRequiredError
        work_id = uuid5(NAMESPACE_URL, f"inkfig:video-upload:{user_id}:{video_key}") if video_key else uuid4()
        path = f"{user_id}/{work_id}{extension}"
        staged_videos = self._staged_videos if video_extension else None
        r2_upload = staged_videos is not None
        if r2_upload:
            if data.poster_size is None:
                raise WorkVideoPosterRequiredError
            path = f"{R2_VIDEO_PREFIX}{path}"
        staging = self._review_storage if not video_extension else None
        if data.exhibition_id is not None and not (staging or r2_upload):
            raise StorageUploadError
        if r2_upload:
            bucket = R2_STAGING_BUCKET if data.exhibition_id and self._private_exhibitions else R2_PUBLISHED_BUCKET
        else:
            bucket = CONTENT_REVIEW_BUCKET if staging else self._bucket
        created = await self._repository.create_draft(work_id, user_id, data, bucket, path)
        if created is False and video_key is not None:
            return await self._recover_video_upload(user_id, work_id, data)
        if created is False and data.photo_upload_key is not None:
            return await self._recover_photo_upload(user_id, data.photo_upload_key, None,
                                                    data.exhibition_id, data.resubmitted_from_id)
        poster_upload_url = None
        if staged_videos is not None and data.poster_size is not None:
            upload_url = await staged_videos.create_video_upload(path, data.mime_type, data.file_size)
            poster_upload_url = await staged_videos.create_video_upload(
                poster_path(path), "image/jpeg", data.poster_size,
            )
            token = ""
        else:
            upload_url, token = await (staging or self._storage).create_signed_upload(path)
            if video_extension:
                poster_upload_url, _ = await self._storage.create_signed_upload(poster_path(path))
        return WorkUploadResponse(
            work_id=work_id, object_path=path, upload_url=upload_url,
            upload_token=token, poster_upload_url=poster_upload_url,
            upload_format="raw" if r2_upload or token == "r2" else "multipart",
        )

    async def _recover_video_upload(
        self, user_id: UUID, work_id: UUID, data: CreateWorkUploadRequest,
    ) -> WorkUploadResponse:
        upload = await self._repository.upload_state(work_id, user_id)
        if upload is None:
            raise WorkNotFoundError
        path = upload.path
        if not path.endswith(VIDEO_EXTENSIONS[data.mime_type]) or upload.file_size != data.file_size:
            raise InvalidWorkVideoError(f"draft_metadata_mismatch mime_matches={path.endswith(VIDEO_EXTENSIONS[data.mime_type])} size_matches={upload.file_size == data.file_size} declared_bytes={data.file_size} draft_bytes={upload.file_size}")
        raw = path.startswith(R2_VIDEO_PREFIX)
        if upload.resubmitted_from_id != data.resubmitted_from_id:
            raise WorkNotFoundError
        if upload.exhibition_id != data.exhibition_id or (upload.exhibition_id and not raw):
            raise StorageUploadError
        if upload.published or upload.content_pending:
            return WorkUploadResponse(
                work_id=work_id, object_path=path, upload_url="", upload_token="",
                video_state="pending_review" if upload.content_pending else "published",
            )
        staged = self._staged_videos
        if raw and staged is None:
            raise StorageUploadError
        poster = poster_path(path)
        exists = staged.video_object_exists if raw and staged else self._storage.photo_object_exists
        video_exists, poster_exists = await asyncio.gather(exists(path), exists(poster))
        url, token, poster_url = "", "", None
        if raw and staged:
            if not video_exists:
                url = await staged.create_video_upload(path, data.mime_type, data.file_size)
            if not poster_exists and data.poster_size is not None:
                poster_url = await staged.create_video_upload(poster, "image/jpeg", data.poster_size)
        else:
            if not video_exists:
                url, token = await self._storage.create_signed_upload(path)
            if not poster_exists:
                poster_url, _ = await self._storage.create_signed_upload(poster)
        return WorkUploadResponse(
            work_id=work_id, object_path=path, upload_url=url, upload_token=token,
            poster_upload_url=poster_url, upload_format="raw" if raw else "multipart",
        )

    async def _recover_photo_upload(
        self, user_id: UUID, key: UUID, expected_id: UUID | None, exhibition_id: UUID | None,
        parent: UUID | None = None,
    ) -> WorkUploadResponse:
        work_id = await self._repository.find_photo_upload(user_id, key)
        if work_id is None or (expected_id is not None and work_id != expected_id):
            raise WorkNotFoundError
        upload = await self._repository.upload_state(work_id, user_id)
        if upload is None or upload.resubmitted_from_id != parent or (not upload.published and upload.exhibition_id != exhibition_id):
            raise WorkNotFoundError
        state: Literal["uploaded", "published", "pending_review"] | None = (
            "pending_review" if upload.content_pending else "published" if upload.published else None
        )
        storage = self._photo_storage(upload)
        if state is None and await storage.photo_object_exists(upload.path):
            state = "uploaded"
        url, token = ("", "") if state else await storage.create_signed_upload(upload.path)
        return WorkUploadResponse(
            work_id=work_id, object_path=upload.path, upload_url=url, upload_token=token,
            photo_state=state, upload_format="raw" if token == "r2" else "multipart",
        )

    async def publish(self, work_id: UUID, user_id: UUID) -> Literal["pending_review"] | None:
        upload = await self._repository.upload_state(work_id, user_id)
        if upload is None:
            raise WorkNotFoundError
        if upload.content_pending:
            return "pending_review"
        if upload.exhibition_id and not upload.published:
            if is_video_path(upload.path):
                if not upload.path.startswith(R2_VIDEO_PREFIX):
                    raise StorageUploadError
            elif self._photo_screening is None:
                raise StorageUploadError
        if self._photo_screening is not None and not is_video_path(upload.path):
            if upload.published:
                return None
            return await self._publish_screened_photo(work_id, user_id, upload, self._photo_screening)
        if upload.keyed_photo:
            if not upload.published:
                await self._publish_keyed_photo(work_id, user_id, upload.path)
            return None
        if upload.published:
            return None
        path = upload.path
        if is_video_path(path):
            return await self._publish_video(work_id, user_id, path, upload.exhibition_id, upload.compare_source_path)
        if not path.startswith(R2_VIDEO_PREFIX) and not await self._storage.object_exists(path):
            raise WorkNotFoundError
        if self._media_processor is not None:
            media = await self._media_processor.prepare(path)
            validate_work_image_dimensions(media.width, media.height)
            await self._repository.save_media(work_id, media)
        if not await self._repository.publish(work_id, user_id):
            raise WorkNotFoundError
        if self._embedding_provider is not None:
            try:
                embedding = await self._embedding_provider.embed_image(
                    self._storage.public_url(path)
                )
                await self._repository.save_embedding(
                    work_id, embedding, self._embedding_provider.model_name
                )
            except Exception:
                # Artwork publication must not depend on an external AI provider.
                # Missing embeddings are safe to retry through the backfill workflow.
                logging.getLogger(__name__).exception(
                    "Artwork embedding failed during publication",
                    extra={"work_id": str(work_id)},
                )
                return None
            await self._assign_tags(work_id)
        return None

    def _photo_storage(self, upload: WorkUploadState) -> WorkStorage:
        if upload.exhibition_id and not upload.published and upload.bucket != CONTENT_REVIEW_BUCKET:
            raise StorageUploadError
        if upload.bucket == CONTENT_REVIEW_BUCKET:
            if self._review_storage is None:
                raise StorageUploadError
            return self._review_storage
        return self._storage

    async def _check_replacement(self, source: str | None, data: bytes) -> None:
        if source is None:
            return
        read = getattr(self._storage, "read_private_source", None)
        if read is None:
            raise StorageUploadError
        try:
            previous = await read(source)
        except Exception as error:
            raise StorageUploadError from error
        if previous == data:
            raise ExhibitionError(422, "Change the artwork or at least one field before resubmitting.")

    async def _publish_screened_photo(
        self, work_id: UUID, user_id: UUID, upload: WorkUploadState, screening: PhotoContentScreening,
    ) -> Literal["pending_review"] | None:
        token = await self._repository.claim_photo(work_id, "publish")
        if token is None:
            latest = await self._repository.upload_state(work_id, user_id)
            if latest is not None and latest.content_pending:
                return "pending_review"
            if latest is not None and latest.published:
                return None
            raise PhotoPublicationInProgressError
        temporary = upload.bucket == CONTENT_REVIEW_BUCKET
        hold = False
        try:
            path = upload.path
            original_storage = self._photo_storage(upload)
            if not await original_storage.photo_object_exists(path):
                if temporary or self._review_storage is None or not await self._review_storage.photo_object_exists(path):
                    raise WorkNotFoundError
                original_storage, temporary = self._review_storage, True
            data = await timed("photo.download", original_storage.download_image(path))
            await self._check_replacement(upload.compare_source_path, data)
            mime = upload.mime_type
            if mime is None or self._review_storage is None:
                raise StorageUploadError
            private = upload.exhibition_id is not None and self._private_exhibitions
            processor = self._private_processor if private else self._media_processor

            try:
                vector, flags, rendered = await screening.scan(data, processor)
            except (UnsupportedWorkFileError, WorkImageTooSmallError):
                raise
            except Exception as error:
                logging.getLogger(__name__).exception("Photo content check failed", extra={"work_id": str(work_id)})
                raise StorageUploadError from error
            if processor is not None and rendered is None:
                raise StorageUploadError
            hold = bool(flags and upload.exhibition_id is None)
            media = None
            if hold and not temporary:
                # Old clients may be finishing a draft created before private staging.
                await self._review_storage.upload_original(path, data, mime)
                await self._storage.delete_object(path)
            if hold and temporary and self._private_exhibitions:
                # Snapshot the exact screened bytes outside the expiring upload prefix.
                await self._review_storage.upload_original(path, data, mime)
            if private:
                original = timed("photo.original", self._review_storage.upload_original(path, data, mime))
                if processor is not None and rendered is not None:
                    _, media = await parallel(
                        original, timed("photo.variants", processor.store_rendered(path, rendered)), writing=True,
                    )
                else:
                    await original
            elif not hold:
                if processor is not None and rendered is not None:
                    media = await timed("photo.variants", processor.store_rendered(path, rendered))
                if temporary:
                    await timed("photo.original", self._storage.upload_original(path, data, mime))
            state = await timed("photo.finish", self._repository.finish_screened_photo(
                work_id, user_id, token, media, CONTENT_REVIEW_BUCKET if hold or private else self._bucket,
                vector, screening.model_name, flags,
            ))
            if state is None:
                raise PhotoPublicationInProgressError
        finally:
            await self._release_photo_claim(work_id, "publish", token)
        if temporary and not hold and (not upload.exhibition_id or not self._private_exhibitions):
            await self._clear_private_photo(upload.path)
        return "pending_review" if state == "pending_review" else None

    async def _clear_private_photo(self, path: str) -> None:
        if self._review_storage is not None:
            try:
                await self._review_storage.delete_object(path)
            except Exception:
                logging.getLogger(__name__).exception("Private uploaded photo cleanup failed")

    async def content_review_thumbnail(self, work_id: UUID) -> bytes:
        path = await self._repository.pending_review_path(work_id)
        if not path:
            raise WorkNotFoundError
        if self._thumbnail_renderer is None:
            raise StorageUploadError
        if path.startswith(R2_VIDEO_PREFIX):
            if self._review_videos is None:
                raise StorageUploadError
            data = await self._review_videos.read_review_poster(path)
        else:
            if self._review_storage is None:
                raise StorageUploadError
            data = await self._review_storage.download_image(poster_path(path) if is_video_path(path) else path)
        return await asyncio.to_thread(self._thumbnail_renderer, data)

    async def count_content_reviews(self) -> ContentReviewCounts:
        return await self._repository.count_content_reviews()

    async def content_review_queue(
        self, status: ContentReviewStatus, limit: int, cursor: int,
    ) -> ContentReviewPage:
        rows = await self._repository.list_content_review(status, limit + 1, cursor)
        storage = self._review_storage

        async def preview(item_path: tuple[ContentReviewItem, str | None]) -> ContentReviewItem:
            item, path = item_path
            if path and storage is not None:
                try:
                    if item.is_video:
                        if path.startswith(R2_VIDEO_PREFIX) and self._review_videos is not None:
                            item.video_url, item.image_url = await asyncio.gather(
                                self._review_videos.review_preview(path),
                                self._review_videos.review_preview(poster_path(path)),
                            )
                        else:
                            item.video_url, item.image_url = await asyncio.gather(
                                storage.create_signed_preview(path), storage.create_signed_preview(poster_path(path)),
                            )
                    else:
                        item.image_url = await storage.create_signed_preview(path)
                    item.has_private_thumbnail = self._thumbnail_renderer is not None and bool(item.image_url)
                except StorageUploadError:
                    logging.getLogger(__name__).warning("Content review preview unavailable", extra={"work_id": str(item.work_id)})
            return item

        items = await asyncio.gather(*(preview(row) for row in rows[:limit]))
        return ContentReviewPage(items=items, next_cursor=cursor + limit if len(rows) > limit else None)

    async def decide_content_review(
        self, work_id: UUID, actor: UUID, decision: Literal["approved", "rejected"],
    ) -> None:
        storage = self._review_storage
        if storage is None:
            raise StorageUploadError
        copied_path: str | None = None

        async def apply_media(path: str, mime: str) -> ImageMedia | None:
            nonlocal copied_path
            media: ImageMedia | None
            if path.startswith(R2_VIDEO_PREFIX):
                if self._review_videos is None:
                    raise StorageUploadError
                if decision == "rejected":
                    await self._storage.delete_object(path)
                    await self._review_videos.delete_review_video(path)
                    return None
                media = await self._review_videos.publish_review_video(path, mime)
            elif decision == "rejected":
                await storage.delete_object(path)
                return None
            else:
                data = await storage.download_image(path)
                if is_video_path(path):
                    thumbnail = poster_path(path)
                    image = await storage.download_image(thumbnail)
                    media = await self._poster_processor.prepare_bytes(thumbnail, image) if self._poster_processor else None
                    await self._storage.upload_original(thumbnail, image, "image/jpeg")
                else:
                    media = await self._media_processor.prepare_bytes(path, data) if self._media_processor else None
                await self._storage.upload_original(path, data, mime)
            copied_path = path
            return media

        if not await self._repository.decide_content_review(work_id, actor, decision, self._bucket, apply_media):
            raise WorkNotFoundError
        if copied_path is not None:
            if copied_path.startswith(R2_VIDEO_PREFIX) and self._review_videos is not None:
                try:
                    await self._review_videos.delete_review_video(copied_path)
                except StorageDeleteError:
                    logging.getLogger(__name__).exception("Reviewed video staging cleanup failed")
            else:
                await self._clear_private_photo(copied_path)

    async def _publish_keyed_photo(self, work_id: UUID, user_id: UUID, path: str) -> None:
        token = await self._repository.claim_photo(work_id, "publish")
        if token is None:
            latest = await self._repository.upload_state(work_id, user_id)
            if latest is None:
                raise WorkNotFoundError
            if latest.published:
                return
            raise PhotoPublicationInProgressError
        release = True
        try:
            if not await self._storage.photo_object_exists(path):
                raise WorkNotFoundError
            media = await self._media_processor.prepare(path) if self._media_processor else None
            if media is not None:
                validate_work_image_dimensions(media.width, media.height)
            if not await self._repository.finish_photo_publication(work_id, user_id, token, media):
                raise PhotoPublicationInProgressError
        except asyncio.CancelledError:
            # Cancellation does not necessarily stop Pillow work already running in a thread.
            release = False
            raise
        finally:
            if release:
                await self._release_photo_claim(work_id, "publish", token)
        await self._index_keyed_photo(work_id, path)

    async def _release_photo_claim(
        self, work_id: UUID, stage: Literal["publish", "index"], token: UUID,
    ) -> None:
        try:
            await self._repository.release_photo(work_id, stage, token)
        except Exception:
            logging.getLogger(__name__).exception("Photo claim release failed", extra={"work_id": str(work_id)})

    async def _index_keyed_photo(self, work_id: UUID, path: str) -> None:
        provider = self._embedding_provider
        if provider is None:
            return
        token = None
        indexed = False
        try:
            token = await self._repository.claim_photo(work_id, "index")
            if token is None:
                return
            if not await self._repository.photo_index_has_embedding(work_id):
                vector = await provider.embed_image(self._storage.public_url(path))
                if not await self._repository.save_claimed_photo_embedding(
                    work_id, token, vector, provider.model_name,
                ):
                    return
            indexed = await self._repository.tag_claimed_photo(work_id, token, provider.model_name)
        except Exception:
            logging.getLogger(__name__).exception("Photo indexing failed", extra={"work_id": str(work_id)})
        finally:
            # Leave a failed claim to expire before the next search retries it.
            if token is not None and indexed:
                await self._release_photo_claim(work_id, "index", token)

    async def _stage_flagged_video(
        self, path: str, data: bytes, mime: str, original_storage: WorkStorage,
        poster: VideoPoster | None = None,
    ) -> str:
        if path.startswith(R2_VIDEO_PREFIX):
            if self._review_videos is None:
                raise WorkVideoIndexUnavailableError
            await self._review_videos.stage_review_video(path, data, mime, poster)
            return R2_STAGING_BUCKET
        storage = self._review_storage
        if storage is None:
            raise WorkVideoIndexUnavailableError
        if original_storage is not storage:
            thumbnail = poster_path(path)
            image = await original_storage.download_image(thumbnail)
            await storage.upload_original(path, data, mime)
            await storage.upload_original(thumbnail, image, "image/jpeg")
            await original_storage.delete_object(path)
        return CONTENT_REVIEW_BUCKET

    async def _probe_duration(self, data: bytes, mime: str) -> int:
        if self._duration_reader is None:
            raise WorkVideoIndexUnavailableError
        return await asyncio.to_thread(self._duration_reader, data, mime)

    async def _publish_video(
        self, work_id: UUID, user_id: UUID, path: str, exhibition_id: UUID | None = None,
        compare_source_path: str | None = None,
    ) -> Literal["pending_review"] | None:
        provider, processor, poster = self._embedding_provider, self._video_processor, self._poster_processor
        if provider is None or processor is None or poster is None:
            raise WorkVideoIndexUnavailableError
        token = await self._repository.claim_video(work_id, user_id)
        if token is None:
            latest = await self._repository.upload_state(work_id, user_id)
            if latest is None:
                raise WorkNotFoundError
            if latest.content_pending:
                return "pending_review"
            if latest.published:
                return None
            raise VideoPublicationInProgressError
        release = True
        mime = "video/mp4" if path.endswith(".mp4") else "video/webm"
        try:
            async with asyncio.timeout(self._video_processing_seconds):
                original_storage = self._storage
                if not path.startswith(R2_VIDEO_PREFIX):
                    if not await original_storage.photo_object_exists(path):
                        if self._review_storage is None or not await self._review_storage.photo_object_exists(path):
                            raise WorkNotFoundError
                        original_storage = self._review_storage
                    if not await original_storage.photo_object_exists(poster_path(path)):
                        raise WorkNotFoundError
                data = await timed("video.download", original_storage.download_image(path))
                await self._check_replacement(compare_source_path, data)
                digest = sha256(data).hexdigest()
                review_match: VideoReviewMatch | None = None
                prepared_poster = None
                if self._video_screening is not None:
                    screening = self._video_screening
                    model = provider.model_name

                    async def screen_and_checkpoint() -> VideoScreeningCheckpoint:
                        saved = await self._repository.video_screening_checkpoint(work_id, token, digest, model)
                        if saved is not None:
                            return saved
                        scanned, frames = await screening.scan(data, mime)
                        if not await timed("video.checkpoint", self._repository.save_video_screening(
                            work_id, token, digest, model, scanned, frames,
                        )):
                            raise VideoPublicationInProgressError
                        return scanned

                    if path.startswith(R2_VIDEO_PREFIX) and self._staged_videos is not None:
                        checkpoint, prepared_poster = await parallel(
                            screen_and_checkpoint(), timed("video.poster", self._staged_videos.prepare_poster(path))
                        )
                    else:
                        checkpoint = await screen_and_checkpoint()
                    embedding, review_match = checkpoint.clip_embedding, checkpoint.match
                    duration_ms = checkpoint.duration_ms or await self._probe_duration(data, mime)
                    if review_match is not None and exhibition_id is None:
                        bucket = await self._stage_flagged_video(path, data, mime, original_storage, prepared_poster)
                        if not await self._repository.hold_screened_video(
                            work_id, user_id, token, provider.model_name, checkpoint, bucket, duration_ms,
                        ):
                            raise VideoPublicationInProgressError
                        release = False
                        return "pending_review"
                else:
                    duration_ms = await self._probe_duration(data, mime)
                    existing = await self._repository.video_checkpoint(work_id, token, digest, provider.model_name)
                    if existing is None:
                        clip = await asyncio.to_thread(processor, data, mime)
                        existing = await provider.embed_video(clip)
                        if not await self._repository.checkpoint_video(work_id, token, digest, provider.model_name, existing):
                            raise VideoPublicationInProgressError
                    embedding = existing
                if path.startswith(R2_VIDEO_PREFIX):
                    if self._staged_videos is None:
                        raise WorkVideoIndexUnavailableError
                    if exhibition_id is not None and self._private_exhibitions:
                        thumbnail = await self._staged_videos.store_exhibition_video(path, data, mime, prepared_poster)
                    else:
                        thumbnail = await self._staged_videos.publish_video_media(path, data, mime, prepared_poster)
                elif original_storage is not self._storage:
                    thumbnail_path = poster_path(path)
                    image = await original_storage.download_image(thumbnail_path)
                    thumbnail = await poster.prepare_bytes(thumbnail_path, image)
                    await self._storage.upload_original(path, data, mime)
                    await self._storage.upload_original(thumbnail_path, image, "image/jpeg")
                else:
                    thumbnail = await poster.prepare(poster_path(path))
            if not await timed("video.finish", self._repository.publish_video(
                work_id, user_id, thumbnail, embedding, provider.model_name, token, duration_ms, review_match,
            )):
                raise VideoPublicationInProgressError
            release = False  # Successful publication removes the claim in its transaction.
            return None
        except (ExhibitionError, InvalidWorkVideoError, UnsupportedWorkFileError, StorageUploadError,
                WorkNotFoundError, VideoPublicationInProgressError, WorkVideoIndexUnavailableError):
            raise
        except asyncio.CancelledError:
            # Cancelling an await does not stop PyAV or S3 work already running in a thread.
            release = False
            raise
        except TimeoutError as error:
            release = False
            raise WorkVideoIndexUnavailableError from error
        except Exception as error:
            logging.getLogger(__name__).exception("Video indexing failed", extra={"work_id": str(work_id)})
            raise WorkVideoIndexUnavailableError from error
        finally:
            if release:
                try:
                    await self._repository.release_video(work_id, token)
                except Exception:
                    logging.getLogger(__name__).exception("Video claim release failed", extra={"work_id": str(work_id)})

    async def _assign_tags(self, work_id: UUID) -> None:
        if self._tag_service is not None:
            try:
                await self._tag_service.assign(work_id)
            except Exception:
                logging.getLogger(__name__).exception(
                    "Automatic artwork tagging failed", extra={"work_id": str(work_id)}
                )

    async def search(
        self,
        query: str,
        viewer_id: UUID | None,
        limit: int,
        type_code: str | None = None,
        cursor: int = 0,
        owner_id: UUID | None = None,
    ) -> WorkSearchFeedResponse:
        normalized = " ".join(query.split())
        if len(normalized) < 3:
            items = await self._repository.search_published(
                viewer_id, None, limit + 1, type_code, self._min_similarity, cursor, owner_id,
                literal_query=normalized,
            )
            next_cursor = cursor + limit if len(items) > limit else None
            return WorkSearchFeedResponse(items=items[:limit], next_cursor=next_cursor)
        if self._embedding_provider is None:
            raise WorkSearchUnavailableError
        try:
            if not self._background_index_repair:
                await self.repair_missing_embeddings()
            embedding = await self._embedding_provider.embed_query(normalized)
        except Exception as error:
            raise WorkSearchUnavailableError from error
        items = await self._repository.search_published(
            viewer_id,
            embedding,
            limit + 1,
            type_code,
            self._min_similarity,
            cursor,
            owner_id,
        )
        next_cursor = cursor + limit if len(items) > limit else None
        return WorkSearchFeedResponse(items=items[:limit], next_cursor=next_cursor)

    async def repair_missing_embeddings(self) -> None:
        if self._embedding_provider is None:
            return
        provider = self._embedding_provider
        # Keep each repair batch bounded.
        keyed = await self._repository.pending_photo_indexes(1)
        for work_id, path in keyed:
            await self._index_keyed_photo(work_id, path)
        pending = await self._repository.list_unembedded_paths(5 - len(keyed))

        async def embed(work_id: UUID, path: str) -> tuple[UUID, list[float]] | None:
            try:
                embedding = await provider.embed_image(self._storage.public_url(path))
                return work_id, embedding
            except Exception:
                # A failed item remains eligible for a later bounded retry.
                logging.getLogger(__name__).exception(
                    "Artwork embedding backfill failed", extra={"work_id": str(work_id)}
                )
                return None

        embedded = await asyncio.gather(
            *(embed(work_id, path) for work_id, path in pending)
        )
        for result in embedded:
            if result is not None:
                await self._repository.save_embedding(
                    result[0], result[1], provider.model_name
                )
                await self._assign_tags(result[0])

    async def gallery_wall(self) -> list[GalleryWallWork]:
        return await self._repository.list_gallery_wall(limit=6)

    async def feed(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: datetime | None,
        type_code: str | None = None,
        owner_id: UUID | None = None,
    ) -> WorkFeedResponse:
        items = await self._repository.list_published(
            viewer_id, limit + 1, before, type_code, owner_id=owner_id
        )
        next_cursor = items[limit - 1].created_at if len(items) > limit else None
        return WorkFeedResponse(items=items[:limit], next_cursor=next_cursor)

    async def get_published(
        self, work_id: UUID, viewer_id: UUID | None, exhibition_id: UUID | None = None
    ) -> WorkResponse:
        context = {"exhibition_id": exhibition_id} if exhibition_id is not None else {}
        items = await self._repository.list_published(
            viewer_id, 1, None, None, work_id=work_id, **context
        )
        if not items:
            raise WorkNotFoundError
        return items[0]

    async def profile_feed(
        self,
        user_id: UUID,
        limit: int,
        before: datetime | None,
        liked: bool = False,
        saved: bool = False,
    ) -> WorkFeedResponse:
        items = await self._repository.list_published(
            user_id,
            limit + 1,
            before,
            None,
            owner_id=None if liked or saved else user_id,
            liked_by_id=user_id if liked else None,
            saved_by_id=user_id if saved else None,
        )
        next_cursor = items[limit - 1].created_at if len(items) > limit else None
        return WorkFeedResponse(items=items[:limit], next_cursor=next_cursor)

    async def public_profile_feed(
        self,
        profile_user_id: UUID,
        viewer_id: UUID | None,
        limit: int,
        before: datetime | None,
    ) -> WorkFeedResponse:
        items = await self._repository.list_published(
            viewer_id,
            limit + 1,
            before,
            None,
            owner_id=profile_user_id,
        )
        next_cursor = items[limit - 1].created_at if len(items) > limit else None
        return WorkFeedResponse(items=items[:limit], next_cursor=next_cursor)

    async def like(self, work_id: UUID, user_id: UUID, liked: bool) -> None:
        if not await self._repository.set_like(work_id, user_id, liked):
            raise WorkNotFoundError

    async def save(self, work_id: UUID, user_id: UUID, saved: bool) -> None:
        if not await self._repository.set_save(work_id, user_id, saved):
            raise WorkNotFoundError

    async def update(
        self, work_id: UUID, user_id: UUID, data: UpdateWorkRequest, *, pending_submission_id: UUID | None = None
    ) -> None:
        if not await self._repository.update_metadata(
            work_id, user_id, data, pending_submission_id=pending_submission_id
        ):
            raise WorkNotFoundError

    async def delete(self, work_id: UUID, user_id: UUID) -> None:
        path = await self._repository.owned_storage_path(work_id, user_id)
        if path is None:
            raise WorkNotFoundError
        if self._private_exhibitions:
            await self._storage.archive_public(path)
        else:
            await self._storage.delete_object(path)
        if not await self._repository.delete_owned(work_id, user_id):
            raise WorkNotFoundError

    async def delete_as_moderator(
        self, work_id: UUID, moderator_id: UUID, request: ModerateWorkDeletionRequest
    ) -> None:
        target = await self._repository.moderation_target(work_id)
        if target is None:
            raise WorkNotFoundError
        if self._private_exhibitions:
            await self._storage.archive_public(target.storage_path)
        else:
            await self._storage.delete_object(target.storage_path)
        if not await self._repository.delete_moderated(
            target, moderator_id, request.reason
        ):
            raise WorkNotFoundError
