from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from src.entities.dto.media import ImageSize
from src.entities.dto.exhibitions import Exhibition


class LeaderboardItem(BaseModel):
    unavailable: bool = False
    rank: int
    work_id: UUID
    title: str
    artist_name: str
    artist_avatar_url: str | None
    image_url: str
    preview_sizes: list[ImageSize] | None = None
    video_url: str | None = None
    video_duration_ms: int | None = None
    type_name_en: str
    type_name_ar: str
    average: float
    vote_count: int
    leaderboard_score: float


class ExhibitionLeaderboard(BaseModel):
    exhibition: Exhibition
    fetched_at: datetime
    started: bool
    voting_open: bool
    total: int
    items: list[LeaderboardItem]
    next_cursor: int | None
