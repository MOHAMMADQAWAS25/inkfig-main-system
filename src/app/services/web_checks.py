"""Advisory checks have no authority to change an exhibition decision."""
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from src.entities.dto.exhibitions import WebCheck, WebSource


@dataclass(frozen=True)
class WebJob:
    work_id: UUID
    path: str
    attempt: int


class WebStore(Protocol):
    async def claim(self, work_id: UUID | None) -> WebJob | None: ...
    async def finish(self, job: WebJob, result: WebCheck) -> None: ...


async def check_next(
    store: WebStore,
    read: Callable[[str], Awaitable[bytes]],
    detect: Callable[[bytes], Awaitable[list[WebSource]]],
    work_id: UUID | None = None,
) -> bool:
    job = await store.claim(work_id)
    if job is None:
        return False
    try:
        sources = await detect(await read(job.path))
        result = WebCheck(status="matched" if sources else "clear", sources=sources)
    except Exception:
        # An outage is never a negative match. Don't log provider bodies or R2 URLs.
        result = WebCheck(status="retrying" if job.attempt < 3 else "unavailable", sources=[])
    await store.finish(job, result)
    return True
