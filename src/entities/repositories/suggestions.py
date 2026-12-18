from typing import Literal, Protocol
from pydantic import Field
from uuid import UUID

from pydantic import BaseModel


class Suggestion(BaseModel):
    phrase: str
    trending: bool
    score: float


class SuggestionAction(BaseModel):
    phrase: str = Field(min_length=3, max_length=60)
    action: Literal["approve", "hide", "block", "seed"]
    tag_key: str | None = Field(None, max_length=100)


class ManagedSuggestion(BaseModel):
    phrase: str
    state: str
    searches: int
    engagements: int
    tag_key: str | None


class SearchSignal(BaseModel):
    phrase: str
    key: str
    viewer: UUID
    works: list[UUID]
    receipt: UUID
    voter: bytes
    replay: bytes
    group_secret: bytes = Field(exclude=True, repr=False)
    quota: bytes
    vocabulary: list[str]


class SuggestionStore(Protocol):
    async def find(self, prefix: str, viewer: UUID | None, category: str | None,
                   owner: UUID | None, fuzzy: bool) -> list[Suggestion]: ...

    async def record(self, signal: SearchSignal) -> None: ...

    async def manage(self, action: SuggestionAction, key: str) -> bool: ...

    async def catalog(self) -> list[ManagedSuggestion]: ...

    async def engage(self, receipt: UUID) -> None: ...
