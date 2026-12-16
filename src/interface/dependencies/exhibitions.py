from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.exhibition_service import ExhibitionService
from src.infrastructure.config.settings import Settings, get_settings
from src.infrastructure.db.postgres.session import get_database_session
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.integrations.r2_video_storage import work_storage
from src.infrastructure.integrations.work_media import ArtworkMediaProcessor
from src.infrastructure.repositories.exhibition_repository import (
    SqlAlchemyExhibitionRepository,
)


def get_exhibition_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ExhibitionService:
    if settings.media_storage_mode == "r2":
        from src.infrastructure.integrations.r2_images import BannerProcessor, R2ImageStorage
        assets = R2ImageStorage(settings, "exhibitions")
        return ExhibitionService(SqlAlchemyExhibitionRepository(
                                     session, assets, work_storage(settings),
                                     web_detection=settings.web_detection_enabled),
                                 assets, BannerProcessor(assets))
    banners = SupabaseWorkStorage(
        settings.supabase_url, settings.supabase_secret_key, "exhibition-banners"
    )
    works = work_storage(settings)
    return ExhibitionService(
        SqlAlchemyExhibitionRepository(session, banners, works, banner_variants=bool(settings.supabase_url)),
        banners,
        ArtworkMediaProcessor(banners),
    )
