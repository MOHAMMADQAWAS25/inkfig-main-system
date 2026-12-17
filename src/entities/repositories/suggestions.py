from typing import Protocol
from uuid import UUID

from pydantic import BaseModel


class Suggestion(BaseModel):
    phrase: str
    trending: bool
    score: float


class SuggestionStore(Protocol):
    async def find(self, prefix: str, viewer: UUID | None, category: str | None,
                   owner: UUID | None, fuzzy: bool) -> list[Suggestion]: ...

    async def record(self, phrase: str, receipt: UUID, matched: bool) -> None: ...

    async def engage(self, receipt: UUID) -> None: ...
