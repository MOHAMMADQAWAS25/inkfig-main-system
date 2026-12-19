from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from src.entities.dto.engagement import Observation


@dataclass(frozen=True)
class ViewSignal:
    work_id: UUID
    milliseconds: int
    score: float


class EngagementStore(Protocol):
    async def eligible_media(self, viewer: UUID, ids: list[UUID]) -> dict[UUID, tuple[bool, int | None]]: ...
    async def record(self, viewer: UUID, signals: list[ViewSignal]) -> None: ...
    async def feedback(self, viewer: UUID, work: UUID, hidden: bool) -> bool: ...


def measure(event: Observation, video: bool, duration: int | None) -> ViewSignal | None:
    if event.kind == "seen":
        return ViewSignal(event.work_id, 0, 0)
    if video != (event.kind == "video"):
        return None
    if video:
        if not duration or duration < 1 or event.duration_ms < min(3000, duration):
            return None
        watched = min(event.duration_ms, duration)
        # A very short loop cannot earn the weight of a sustained view.
        score = 0.75 * (watched / duration) * min(1, watched / 5000)
    else:
        if event.duration_ms < 3000:
            return None
        watched = min(30000, event.duration_ms)
        score = 0.5 * (watched / 30000) ** 0.65
    return ViewSignal(event.work_id, watched, round(score, 5))


class EngagementService:
    def __init__(self, store: EngagementStore) -> None:
        self.store = store

    async def observe(self, viewer: UUID, events: list[Observation]) -> None:
        media = await self.store.eligible_media(viewer, list({e.work_id for e in events}))
        best: dict[UUID, ViewSignal] = {}
        for event in events:
            if event.work_id not in media:
                continue
            signal = measure(event, *media[event.work_id])
            previous = best.get(event.work_id)
            if signal and (previous is None or signal.score > previous.score):
                best[event.work_id] = signal
        if best:
            await self.store.record(viewer, list(best.values()))

    async def feedback(self, viewer: UUID, work: UUID, hidden: bool) -> bool:
        return await self.store.feedback(viewer, work, hidden)
