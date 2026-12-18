from dataclasses import dataclass
from datetime import datetime
import re
from unicodedata import normalize
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

from src.entities.dto.media import ImageMedia, ImageSize
from src.entities.dto.work_exhibitions import WorkExhibition
from src.entities.dto.exhibition_ratings import WorkRatingSummary
from src.entities.work_video_rules import MAX_VIDEO_POSTER_BYTES


class WorkTypeNames(BaseModel):
    name_en: str = Field(min_length=1, max_length=120)
    name_ar: str = Field(min_length=1, max_length=120)

    @field_validator("name_en", "name_ar", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        return " ".join(value.split()) if isinstance(value, str) else value

    @field_validator("name_en")
    @classmethod
    def validate_english_name(cls, value: str) -> str:
        if not re.search(r"[a-z0-9]", normalize("NFKD", value).lower()):
            raise ValueError("Enter an English category name.")
        return value

class SaveWorkTypeGroupRequest(WorkTypeNames):
    position: int = Field(ge=0, le=10000)


class WorkTypeGroupResponse(SaveWorkTypeGroupRequest):
    group_id: UUID


class WorkTypeResponse(BaseModel):
    type_id: UUID
    code: str
    name_en: str
    name_ar: str
    group: WorkTypeGroupResponse
    position: int
    direct_selection: bool


class UpdateWorkTypeRequest(WorkTypeNames):
    group_id: UUID


class CreateWorkTypeRequest(UpdateWorkTypeRequest):
    pass


class WorkLinkRequest(BaseModel):
    url: HttpUrl
    label: str | None = Field(default=None, max_length=20)


class WorkLinkResponse(BaseModel):
    url: str
    label: str | None = None


@dataclass(frozen=True)
class WorkUploadState:
    path: str
    published: bool = False
    keyed_photo: bool = False
    file_size: int | None = None
    bucket: str | None = None
    exhibition_id: UUID | None = None
    content_pending: bool = False
    mime_type: str | None = None
    compare_source_path: str | None = None
    resubmitted_from_id: UUID | None = None


class WorkCategorySelection(BaseModel):
    type_id: UUID
    secondary_type_id: UUID | None = None

    @model_validator(mode="after")
    def categories_must_be_distinct(self) -> "WorkCategorySelection":
        if self.type_id == self.secondary_type_id:
            raise ValueError("Artwork categories must be distinct.")
        return self


class CreateWorkUploadRequest(WorkCategorySelection):
    resubmitted_from_id: UUID | None = None

    @model_validator(mode="after")
    def require_exhibition_for_retry(self) -> "CreateWorkUploadRequest":
        if self.resubmitted_from_id and not self.exhibition_id:
            raise ValueError("A resubmission requires an exhibition.")
        return self

    exhibition_id: UUID | None = None
    title: str = Field(min_length=3, max_length=60)
    description: str = Field(default="", max_length=1000)
    links: list[WorkLinkRequest] = Field(default_factory=list, max_length=5)
    file_name: str = Field(min_length=1, max_length=255)
    mime_type: str
    file_size: int = Field(gt=0, le=10_485_760)
    video_upload_key: UUID | None = None
    photo_upload_key: UUID | None = None
    photo_draft_id: UUID | None = None
    poster_size: int | None = Field(default=None, gt=0, le=MAX_VIDEO_POSTER_BYTES)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        title = value.strip()
        if len(title) < 3:
            raise ValueError("Work title must contain 3 to 60 characters.")
        return title

    @model_validator(mode="after")
    def links_must_be_unique(self) -> "CreateWorkUploadRequest":
        if self.photo_draft_id is not None and self.photo_upload_key is None:
            raise ValueError("A photo upload key is required to recover a draft.")
        urls = [str(link.url) for link in self.links]
        if len(urls) != len(set(urls)):
            raise ValueError("Work links must be unique.")
        return self


class UpdateWorkRequest(WorkCategorySelection):
    title: str = Field(min_length=3, max_length=60)
    description: str = Field(default="", max_length=1000)
    links: list[WorkLinkRequest] = Field(default_factory=list, max_length=5)

    @field_validator("title")
    @classmethod
    def title_must_have_content(cls, value: str) -> str:
        return CreateWorkUploadRequest.normalize_title(value)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def links_must_be_unique(self) -> "UpdateWorkRequest":
        urls = [str(link.url) for link in self.links]
        if len(urls) != len(set(urls)):
            raise ValueError("Work links must be unique.")
        return self


class ModerateWorkDeletionRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=255)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized) < 3:
            raise ValueError("Deletion reason must contain 3 to 255 characters.")
        return normalized


class ModeratedWorkTarget(BaseModel):
    work_id: UUID
    owner_user_id: UUID
    type_id: UUID
    title: str
    description: str
    storage_bucket: str
    storage_path: str
    mime_type: str


class WorkUploadResponse(BaseModel):
    work_id: UUID
    object_path: str
    upload_url: str
    upload_token: str
    poster_upload_url: str | None = None
    upload_format: Literal["multipart", "raw"] = "multipart"
    photo_state: Literal["uploaded", "published", "pending_review"] | None = None
    video_state: Literal["published", "pending_review"] | None = None


class WorkResponse(BaseModel):
    regular_work: bool | None = None
    exhibition_rating: WorkRatingSummary | None = None
    has_exhibition: bool = False
    exhibitions: list[WorkExhibition] = Field(default_factory=list)
    work_id: UUID
    owner_user_id: UUID
    artist_name: str
    artist_avatar_url: str | None = None
    type_id: UUID
    secondary_type_id: UUID | None = None
    secondary_type_name_en: str | None = None
    secondary_type_name_ar: str | None = None
    type_name_en: str
    type_name_ar: str
    title: str
    description: str
    links: list[WorkLinkResponse]
    image_url: str
    video_url: str | None = None
    video_duration_ms: int | None = None
    media: ImageMedia | None = None
    mime_type: str
    like_count: int
    liked_by_me: bool = False
    saved_by_me: bool = False
    created_at: datetime


class GalleryWallWork(BaseModel):
    work_id: UUID
    title: str
    artist_name: str
    width: int
    height: int
    sizes: list[ImageSize]
    like_count: int


class WorkFeedResponse(BaseModel):
    items: list[WorkResponse]
    next_cursor: datetime | None = None


class WorkSearchResponse(WorkResponse):
    search_rank: int = Field(ge=1)
    similarity_score: float | None = Field(ge=-1.0, le=1.0)


class WorkSearchFeedResponse(BaseModel):
    items: list[WorkSearchResponse]
    search_receipt: UUID | None = None
    next_cursor: int | None = Field(default=None, ge=0)
