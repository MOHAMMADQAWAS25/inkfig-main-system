from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.entities.dto.feed import FeedCardResponse, FeedPosition


@dataclass(frozen=True)
class CandidateInfo:
    artist: UUID
    prior: int
    topic: str | None
    shown: int
    discouraged: bool


@dataclass(frozen=True)
class FeedCandidates:
    following: list[UUID]
    interests: list[UUID]
    recent: list[UUID]
    details: dict[UUID, CandidateInfo] = field(default_factory=dict)


@dataclass(frozen=True)
class HomeFeedSnapshot:
    snapshot_id: UUID
    as_of: datetime
    work_ids: list[UUID]


class PersonalizedFeedRepository(Protocol):
    async def candidates(
        self, viewer_id: UUID, type_code: str | None, as_of: datetime, size: int
    ) -> FeedCandidates: ...

    async def save_snapshot(
        self, viewer_id: UUID, type_code: str | None, snapshot: HomeFeedSnapshot
    ) -> None: ...

    async def get_snapshot(
        self, viewer_id: UUID, type_code: str | None, snapshot_id: UUID
    ) -> HomeFeedSnapshot | None: ...

    async def cards(
        self, viewer_id: UUID, type_code: str | None, work_ids: list[UUID], limit: int
    ) -> list[FeedCardResponse]: ...

    async def tail(
        self, viewer_id: UUID, type_code: str | None, snapshot: HomeFeedSnapshot,
        before: FeedPosition | None, limit: int,
    ) -> list[FeedCardResponse]: ...
