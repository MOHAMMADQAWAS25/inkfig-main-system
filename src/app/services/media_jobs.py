from collections.abc import Awaitable, Callable
from uuid import UUID

from src.entities.dto.exhibitions import ExhibitionError
from src.entities.exceptions.works import (
    InvalidWorkVideoError, UnsupportedWorkFileError, WorkImageTooSmallError, WorkImageTooLargeError,
    WorkNotFoundError,
)
from src.entities.media_jobs import JobStore, MediaJob


class PublicationJobs:
    def __init__(self, store: JobStore, send: Callable[[MediaJob], Awaitable[None]]):
        self.store = store
        self.send = send

    async def submit(self, work: UUID, owner: UUID) -> MediaJob:
        job = await self.store.schedule(work, owner)
        if not job:
            raise WorkNotFoundError
        if job.should_dispatch:
            await self.send(job)
        return job

    async def process(
        self, job_id: UUID, kind: str, attempt: int,
        publish: Callable[[UUID, UUID], Awaitable[str | None]],
    ) -> UUID | None:
        job = await self.store.claim(job_id, kind)
        if job is None:
            return None
        try:
            result = await publish(job.work_id, job.owner)
        except ExhibitionError as error:
            await self.store.finish(job_id, "failed", error.status, error.detail)
        except WorkNotFoundError:
            await self.store.finish(job_id, "failed", 404, "Work not found.")
        except InvalidWorkVideoError:
            await self.store.finish(job_id, "failed", 422, "Invalid video. Use a supported MP4 or WebM clip of 1 to 20 seconds and up to 6 MiB.")
        except WorkImageTooSmallError:
            await self.store.finish(job_id, "failed", 422, "Artwork images must be at least 200 pixels wide and 300 pixels tall.")
        except WorkImageTooLargeError as error:
            await self.store.finish(job_id, "failed", 422, error.detail)
        except UnsupportedWorkFileError:
            await self.store.finish(job_id, "failed", 422, "Invalid image or image exceeds the pixel limit.")
        except Exception:
            if max(attempt, job.attempts) >= 5:
                await self.store.finish(job_id, "failed", 503, "Media processing failed. Please retry.")
            else:
                await self.store.finish(job_id, "queued")
            raise
        else:
            await self.store.finish(job_id, result or "published")
            return job.work_id
        return None
