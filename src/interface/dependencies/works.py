from src.app.services.engagement import EngagementService
from src.infrastructure.repositories.engagement import SqlEngagementStore
from typing import Annotated

from fastapi import Depends
from src.entities.work_image_rules import validate_work_image_dimensions
from src.app.services.related_artworks_service import RelatedArtworksService
from src.infrastructure.repositories.related_artworks_repository import SqlAlchemyRelatedArtworksRepository
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.media_jobs import PublicationJobs
from src.infrastructure.repositories.media_jobs import SqlJobStore
from src.infrastructure.integrations.publication_queue import dispatch
from src.app.services.personalized_feed import PersonalizedHomeFeed
from src.app.services.work_service import WorkService
from src.app.services.photo_content_screening import PhotoContentScreening
from src.app.services.video_content_screening import VideoContentScreening
from src.infrastructure.integrations.rekognition import RekognitionModerator
from src.app.services.work_tag_service import WorkTagService
from src.infrastructure.config.settings import Settings, get_settings
from src.infrastructure.db.postgres.session import get_database_session
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, work_storage
from src.infrastructure.integrations.voyage_embeddings import (
    VoyageMultimodalEmbeddingClient,
)
from src.infrastructure.integrations.work_media import (
    ArtworkMediaProcessor, ImageDecoder, review_thumbnail, validate_artwork_header,
)
from src.infrastructure.integrations.work_video import prepare_video_embedding_clip, prepare_video_for_screening, read_video_duration_ms
from src.infrastructure.repositories.personalized_feed_repository import SqlAlchemyPersonalizedFeedRepository
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository
from src.infrastructure.repositories.work_tag_repository import SqlAlchemyWorkTagRepository


def get_publication_jobs(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PublicationJobs | None:
    if settings.image_queue_url and settings.video_queue_url:
        return PublicationJobs(SqlJobStore(session), dispatch)
    return None


def get_related_artworks_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> RelatedArtworksService:
    storage = work_storage(settings)
    return RelatedArtworksService(SqlAlchemyRelatedArtworksRepository(session, storage))


def get_work_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> WorkService:
    storage = work_storage(settings)
    embeddings = None
    decoder = ImageDecoder()
    if settings.voyage_api_key or settings.voyage_secret_id:
        embeddings = VoyageMultimodalEmbeddingClient(
            api_key=settings.voyage_api_key,
            secret_id=settings.voyage_secret_id,
            model_name=settings.voyage_model,
            dimension=settings.voyage_embedding_dimension,
            decoder=decoder,
        )
    works = SqlAlchemyWorkRepository(session, storage, web_detection=settings.web_detection_enabled)
    private = storage.private_photos()
    moderator = RekognitionModerator(decoder)
    screening = PhotoContentScreening(embeddings, moderator, validate_artwork_header)
    return WorkService(
        works,
        storage,
        settings.works_bucket,
        embeddings,
        settings.voyage_min_similarity,
        ArtworkMediaProcessor(storage, validate_work_image_dimensions, decoder),
        WorkTagService(SqlAlchemyWorkTagRepository(session), embeddings),
        PersonalizedHomeFeed(SqlAlchemyPersonalizedFeedRepository(session, works)),
        prepare_video_embedding_clip,
        ArtworkMediaProcessor(storage),
        storage if isinstance(storage, R2VideoWorkStorage) else None,
        screening,
        private,
        VideoContentScreening(embeddings, moderator, prepare_video_for_screening),
        storage if isinstance(storage, R2VideoWorkStorage) else None,
        thumbnail_renderer=review_thumbnail,
        duration_reader=read_video_duration_ms,
        background_index_repair=bool(settings.image_queue_url and settings.video_queue_url),
        video_processing_seconds=70 if settings.media_job_kind == "video" else 24,
        private_exhibitions=settings.media_storage_mode == "r2",
        durable_deletions=settings.media_storage_mode == "r2",
        private_processor=ArtworkMediaProcessor(private, validate_work_image_dimensions, decoder),
    )


def get_engagement_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
) -> EngagementService:
    return EngagementService(SqlEngagementStore(session))
