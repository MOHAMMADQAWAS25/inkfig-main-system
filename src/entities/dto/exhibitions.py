from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator
from src.entities.dto.media import ImageSize
from src.entities.dto.exhibition_ratings import RatingState


College = Literal[
    "islamic-studies",
    "science-technology",
    "agriculture",
    "finance-management",
    "nursing",
    "humanities-education",
    "pharmacy",
    "law-political-science",
    "information-technology",
    "graduate-studies",
    "medicine",
    "professions-applied-sciences",
    "applied-health-sciences",
]


class ExhibitionFields(BaseModel):
    # Null means all colleges. Never interpret an empty selection as open admission.
    allowed_colleges: list[College] | None = Field(default=None, min_length=1, max_length=13)
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=5000)
    event_at: datetime
    event_ends_at: datetime | None = None
    participation_opens_at: datetime
    participation_closes_at: datetime

    @field_validator("allowed_colleges")
    @classmethod
    def distinct_colleges(cls, value: list[College] | None) -> list[College] | None:
        if value is not None and len(set(value)) != len(value):
            raise ValueError("Select each college only once.")
        return value

    @field_validator("name", "description")
    @classmethod
    def nonblank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field is required.")
        return value

    @model_validator(mode="after")
    def dates(self) -> "ExhibitionFields":
        if self.event_ends_at is None:
            self.event_ends_at = self.event_at + timedelta(hours=24)
        values = (
            self.event_at,
            self.event_ends_at,
            self.participation_opens_at,
            self.participation_closes_at,
        )
        if any(value.tzinfo is None or value.utcoffset() is None for value in values):
            raise ValueError("Dates must include a timezone.")
        if self.event_ends_at <= self.event_at:
            raise ValueError("The exhibition must end after it starts.")
        if (
            not self.participation_opens_at
            < self.participation_closes_at
            <= self.event_at
        ):
            raise ValueError(
                "Participation must open before closing and close by the event date."
            )
        return self


class ExhibitionInput(ExhibitionFields):
    name: str = Field(min_length=3, max_length=80)
    description: str = Field(min_length=3, max_length=1000)

    @field_validator("name", "description")
    @classmethod
    def text_minimum(cls, value: str) -> str:
        if len(value) < 3:
            raise ValueError("This field must contain at least 3 characters.")
        return value


class ExhibitionCreateInput(ExhibitionInput):
    logo_object_path: str = Field(min_length=1, max_length=512)


class Exhibition(ExhibitionFields):
    exhibition_id: UUID
    creator_user_id: UUID
    banner_url: str | None = None
    banner_sizes: list[ImageSize] | None = None
    logo_url: str | None = None
    created_at: datetime
    participation_open: bool = False


class ExhibitionPage(BaseModel):
    items: list[Exhibition]
    next_cursor: int | None = None


class EligibleExhibitionPage(ExhibitionPage):
    college_mismatch: bool = False


class WithdrawalInput(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)

    @field_validator("reason")
    @classmethod
    def trim_reason(cls, value: str | None) -> str | None:
        return value.strip() or None if value else None


class WithdrawalReviewInput(BaseModel):
    status: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def rejection_reason(self) -> "WithdrawalReviewInput":
        self.reason = self.reason.strip() if self.reason else None
        if self.status == "rejected" and not self.reason:
            raise ValueError("A rejection reason is required.")
        if self.status == "rejected" and self.reason and not 3 <= len(self.reason) <= 255:
            raise ValueError("A rejection reason must contain 3 to 255 characters.")
        return self


class ReviewInput(WithdrawalReviewInput):
    delete_media: bool = Field(default=False, strict=True)
    allow_resubmission: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def validate_decision(self) -> "ReviewInput":
        if self.status == "rejected" and self.allow_resubmission is None:
            raise ValueError("Choose whether to allow resubmission.")
        if self.status != "rejected" and (self.delete_media or self.allow_resubmission is not None):
            raise ValueError("Resubmission and file deletion apply only to rejection.")
        return self


class BlockInput(BaseModel):
    duration_hours: Literal[1, 24, 168, 720] | None = None
    level: Literal["full", "participation"] = "full"
    reason: str = Field(min_length=3, max_length=255)

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if len(value.strip()) < 3:
            raise ValueError("A blocking reason must contain at least 3 characters.")
        return value.strip()


class RemovalInput(BaseModel):
    reason: str = Field(max_length=255)

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if len(value.strip()) < 3:
            raise ValueError("A removal reason must contain at least 3 characters.")
        return value.strip()


class DuplicateMatch(BaseModel):
    exhibition_id: UUID
    exhibition_name: str
    submission_id: UUID
    work_id: UUID
    similarity: float = Field(ge=0.80, le=1)


class SubmissionAttempt(BaseModel):
    allow_resubmission: bool
    media_removed: bool = False
    submission_id: UUID
    attempt_number: int
    status: str
    rejection_reason: str | None
    reviewer_name: str | None
    reviewed_at: datetime | None
    created_at: datetime
    media_replaced: bool
    resubmitted_from_id: UUID | None
    next_submission_id: UUID | None


class ParticipantRestriction(BaseModel):
    expires_at: datetime | None = None
    scope: Literal["single", "participation"]
    level: Literal["full", "participation"]
    reason: str | None
    actor: str | None
    created_at: datetime | None


class WebSource(BaseModel):
    kind: Literal["full", "partial"]
    url: str
    image_url: str | None = None


class WebCheck(BaseModel):
    status: Literal["pending", "retrying", "matched", "clear", "unavailable"]
    sources: list[WebSource]


class Submission(BaseModel):
    allow_resubmission: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    web_check: WebCheck | None = Field(default=None, exclude_if=lambda value: value is None)
    restrictions: list[ParticipantRestriction] | None = Field(default=None, exclude_if=lambda value: value is None)
    suspended: bool = Field(default=False, exclude_if=lambda value: not value)
    attempt_number: int = Field(default=1, exclude_if=lambda value: value == 1)
    resubmitted_from_id: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    next_submission_id: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    history_id: int | None = Field(default=None, exclude_if=lambda value: value is None)
    action: str | None = Field(default=None, exclude_if=lambda value: value is None)
    actor_name: str | None = Field(default=None, exclude_if=lambda value: value is None)
    removal_reason: str | None = Field(default=None, exclude_if=lambda value: value is None)
    archived_preview: bool = Field(default=False, exclude_if=lambda value: not value)
    possible_duplicate: DuplicateMatch | None = Field(default=None, exclude_if=lambda value: value is None)
    possible_explicit_content: bool = False
    content_flag_timestamp_ms: int | None = None
    artwork_available: bool = True
    media_removed: bool = False
    exhibition_upload: bool = False
    blocked_in_exhibition: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    rating: RatingState = Field(default_factory=RatingState)
    submission_id: UUID
    work_id: UUID
    user_id: UUID
    artist_name: str
    artist_avatar_url: str | None = None
    title: str
    description: str = ""
    type_name_en: str = ""
    type_name_ar: str = ""
    image_url: str
    preview_sizes: list[ImageSize] | None = None
    video_url: str | None = None
    video_duration_ms: int | None = None
    status: str
    rejection_reason: str | None
    created_at: datetime
    withdrawal_status: str | None = None
    withdrawal_reason: str | None = None
    withdrawal_requested_at: datetime | None = None
    withdrawal_review_reason: str | None = None


class SubmissionPage(BaseModel):
    counts: dict[str, int] | None = Field(default=None, exclude_if=lambda value: value is None)
    items: list[Submission]
    next_cursor: int | None = None


class BannerUploadInput(BaseModel):
    mime_type: Literal["image/jpeg", "image/png", "image/webp"]
    file_size: int = Field(gt=0, le=10_485_760)


class LogoUploadInput(BaseModel):
    mime_type: Literal["image/png", "image/webp"]
    file_size: int = Field(gt=0, le=2 * 1024 * 1024)


class BannerCompleteInput(BaseModel):
    object_path: str = Field(min_length=1, max_length=512)


class ExhibitionError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        self.status, self.detail = status, detail
        super().__init__(detail)
