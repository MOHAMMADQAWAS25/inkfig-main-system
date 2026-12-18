from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from src.entities.dto.media import ImageSize

CONTENT_REVIEW_BUCKET = "works-review"
CONTENT_REJECTION_REASON = "Your work was removed because it contained explicit content."
ContentReviewStatus = Literal["pending", "approved", "rejected"]


class ContentReviewItem(BaseModel):
    work_id: UUID
    owner_user_id: UUID
    title: str
    artist_name: str
    artist_avatar_url: str | None = None
    image_url: str | None
    preview_sizes: list[ImageSize] | None = None
    has_private_thumbnail: bool = False
    video_url: str | None = None
    video_duration_ms: int | None = None
    is_video: bool = False
    video_timestamp_ms: int | None = None
    status: ContentReviewStatus
    created_at: datetime
    reviewed_at: datetime | None = None
    reviewer_name: str | None = None


class ContentReviewCounts(BaseModel):
    pending_count: int
    approved_count: int
    rejected_count: int


class ContentReviewPage(BaseModel):
    items: list[ContentReviewItem]
    next_cursor: int | None


class ContentReviewDecision(BaseModel):
    status: Literal["approved", "rejected"]
