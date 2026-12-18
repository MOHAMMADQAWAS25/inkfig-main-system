import asyncio
import logging
import re
import hmac
from uuid import UUID

from src.app.services.search_safety import ART_WORDS, normalize_phrase as normalize_phrase, safe_phrase
from src.entities.repositories.suggestions import (
    ManagedSuggestion, SearchSignal, Suggestion, SuggestionAction, SuggestionStore,
)


class Suggestions:
    def __init__(self, store: SuggestionStore, secret: str = ""):
        self.secret = secret.encode()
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

    async def record(self, query: str, receipt: UUID, matched: bool,
                     viewer: UUID | None, works: list[UUID]) -> None:
        if viewer is None or not self.secret or not safe_phrase(query):
            return
        try:
            key = normalize_phrase(query)

            def digest(purpose: str, scope: str) -> bytes:
                return hmac.digest(self.secret, f"inkfig:autocomplete:{purpose}:{viewer}:{scope}".encode(), "sha256")

            async with asyncio.timeout(2):
                await self.store.record(SearchSignal(
                    phrase=" ".join(query.strip().split()), key=key, viewer=viewer,
                    works=works[:50] if matched else [], receipt=receipt,
                    voter=digest("vote", key), replay=digest("repeat", key),
                    group_secret=digest("groups", ""), quota=digest("quota", ""), vocabulary=sorted(set(key.split()) - ART_WORDS),
                ))
        except Exception:
            logging.getLogger(__name__).warning("Skipped suggestion statistics")

    async def catalog(self) -> list[ManagedSuggestion]:
        return await self.store.catalog()

    async def manage(self, action: SuggestionAction) -> bool:
        key = normalize_phrase(action.phrase)
        if not key or (action.action in ("seed", "block") and not safe_phrase(action.phrase)):
            return False
        if action.action == "seed" and not action.tag_key:
            return False
        if action.action != "seed":
            action = action.model_copy(update={"tag_key": None})
        return await self.store.manage(action, key)

    async def engage(self, receipt: UUID) -> None:
        async with asyncio.timeout(2):
            await self.store.engage(receipt)
