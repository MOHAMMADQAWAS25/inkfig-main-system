from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    work_id: UUID
    kind: Literal["seen", "photo", "video"]
    duration_ms: int = Field(default=0, strict=True, ge=0, le=86_400_000)


class Observations(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Guard against a queued request arriving after a different tab switched accounts.
    viewer_id: UUID
    events: list[Observation] = Field(min_length=1, max_length=40)


class FeedFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid")
    viewer_id: UUID
    hidden: bool = Field(strict=True)
