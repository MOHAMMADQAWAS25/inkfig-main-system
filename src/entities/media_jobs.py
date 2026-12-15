from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class MediaJob:
    work_id: UUID
    job_id: UUID
    kind: str
    state: str
    owner: UUID
    error_status: int | None = None
    error_detail: str | None = None
    should_dispatch: bool = False
    attempts: int = 0


class JobStore(Protocol):
    async def schedule(self, work: UUID, owner: UUID) -> MediaJob | None: ...
    async def status(self, work: UUID, owner: UUID) -> MediaJob | None: ...
    async def claim(self, job: UUID, kind: str) -> MediaJob | None: ...
    async def recover(self) -> Sequence[MediaJob]: ...
    async def finish(self, job: UUID, state: str, status: int | None = None,
                     detail: str | None = None) -> None: ...
