from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "inkfig-main-system"
    environment: str = "local"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173"]
    media_storage_mode: Literal["legacy", "r2"] = "legacy"
    google_web_detection: bool = False
    serpapi_web_detection: bool = False
    cf_media_purge_token: str = ""
    cloudflare_zone_id: str = ""
    supabase_url: str = ""
    supabase_secret_key: str = ""
    database_url: str = ""
    jwt_secret: str = ""
    jwt_issuer: str = "inkfig-user-system"
    access_cookie_name: str = "inkfig_access"
    works_bucket: str = "works"
    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_media_base_url: str = ""
    voyage_api_key: str = ""
    voyage_secret_id: str = ""
    voyage_model: str = "voyage-multimodal-3.5"
    voyage_embedding_dimension: int = 1024
    voyage_min_similarity: float = 0.20
    websocket_management_endpoint: str = ""
    watermark_queue_url: str = ""
    image_queue_url: str = ""
    video_queue_url: str = ""
    media_job_kind: Literal["image", "video"] = "image"

    @property
    def web_detection_enabled(self) -> bool:
        return self.media_storage_mode == "r2" and (self.serpapi_web_detection or self.google_web_detection)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
