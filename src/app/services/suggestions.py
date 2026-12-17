import asyncio
import logging
import re
import unicodedata
from uuid import UUID

from src.entities.repositories.suggestions import Suggestion, SuggestionStore


def normalize_phrase(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).lower()
    text = text.translate(str.maketrans("أإآٱى", "ااااي", "ـًٌٍَُِّْٰ"))
    return " ".join(text.split())


class Suggestions:
    def __init__(self, store: SuggestionStore):
        self.store = store

    async def lookup(self, query: str, viewer: UUID | None, category: str | None,
                     owner: UUID | None) -> list[Suggestion]:
        prefix = normalize_phrase(query)
        if not 2 <= len(prefix) <= 60 or not re.fullmatch(r"[a-zء-ي0-9 '-]+", prefix):
            return []
        async with asyncio.timeout(1.5):
            rows = await self.store.find(prefix, viewer, category, owner, False)
            # A short prefix is ambiguous. Only pay for typo matching if needed.
            if not rows and len(prefix) >= 4:
                rows = await self.store.find(prefix, viewer, category, owner, True)
            return rows[:8]

    async def record(self, query: str, receipt: UUID, matched: bool) -> None:
        try:
            async with asyncio.timeout(2):
                await self.store.record(normalize_phrase(query), receipt, matched)
        except Exception:
            # Statistics must never break the completed semantic search.
            logging.getLogger(__name__).warning("Skipped suggestion statistics")

    async def engage(self, receipt: UUID) -> None:
        async with asyncio.timeout(2):
            await self.store.engage(receipt)
