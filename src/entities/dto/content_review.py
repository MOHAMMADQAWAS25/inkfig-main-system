from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

CONTENT_REVIEW_BUCKET = "works-review"
CONTENT_REJECTION_REASON = "Your work was removed because it contained explicit content."
ContentReviewStatus = Literal["pending", "approved", "rejected"]


class ContentReviewItem(BaseModel):
    work_id: UUID
    title: str
    artist_name: str
    image_url: str | None
    video_url: str | None = None
    is_video: bool = False
    video_timestamp_ms: int | None = None
    status: ContentReviewStatus
    created_at: datetime


class ContentReviewPage(BaseModel):
    items: list[ContentReviewItem]
    next_cursor: int | None


class ContentReviewDecision(BaseModel):
    status: Literal["approved", "rejected"]
