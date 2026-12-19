from typing import Any, Protocol
from uuid import UUID

from src.entities.dto.exhibitions import Exhibition, ExhibitionInput, Submission


from src.entities.dto.exhibitions import SubmissionAttempt
from src.entities.dto.works import UpdateWorkRequest


class ExhibitionRepository(Protocol):
    async def attempts(self, exhibition: UUID, source: UUID, owner: UUID | None) -> list[SubmissionAttempt]: ...
    async def resubmit(self, exhibition: UUID, source: UUID, owner: UUID, data: UpdateWorkRequest) -> UUID: ...
    async def leaderboard(self, exhibition_id: UUID, limit: int, cursor: int, type_id: UUID | None = None) -> dict[str, Any]: ...
    async def participation_blocks(self, actor: UUID, target: UUID, limit: int, cursor: int) -> list[dict[str, Any]]: ...
    async def pending_counts(self) -> dict[str, Any]: ...
    async def delete(self, exhibition_id: UUID, actor: UUID | None = None) -> None: ...
    async def withdraw(
        self, exhibition_id: UUID, submission_id: UUID, actor: UUID, reason: str | None
    ) -> None: ...
    async def review_withdrawal(
        self,
        exhibition_id: UUID,
        submission_id: UUID,
        actor: UUID,
        status: str,
        reason: str | None,
    ) -> None: ...
    async def college_mismatch(self, user_id: UUID, exhibition_id: UUID) -> bool: ...
    async def eligible(
        self,
        user_id: UUID,
        limit: int,
        cursor: int,
        exhibition_id: UUID | None = None,
    ) -> list[Exhibition]: ...
    async def allowed(self, user_id: UUID, permission: str) -> bool: ...
    async def list_exhibitions(
        self, limit: int, cursor: int, period: str = "all"
    ) -> list[Exhibition]: ...
    async def get(self, exhibition_id: UUID) -> Exhibition: ...
    async def save(
        self, user_id: UUID, data: ExhibitionInput, exhibition_id: UUID | None,
        *, new_id: UUID | None = None, logo_path: str | None = None,
    ) -> Exhibition: ...
    async def submissions(
        self,
        exhibition_id: UUID,
        viewer: UUID | None,
        scope: str,
        limit: int,
        cursor: int,
        status: str | None = None,
    ) -> list[Submission]: ...
    async def participant_counts(self, exhibition_id: UUID, owner: UUID) -> dict[str, int]: ...
    async def review_counts(self, exhibition_id: UUID) -> dict[str, int]: ...
    async def remove_work(self, exhibition_id: UUID, work_id: UUID, actor: UUID, reason: str) -> None: ...
    async def review(
        self,
        exhibition_id: UUID,
        submission_id: UUID,
        actor: UUID,
        status: str,
        reason: str | None,
        delete_media: bool = False,
        allow_resubmission: bool | None = None,
    ) -> None: ...
    async def block(
        self, exhibition_id: UUID, user_id: UUID, actor: UUID, reason: str | None, level: str = "full",
        duration_hours: int | None = None,
    ) -> None: ...
    async def blocks(
        self, exhibition_id: UUID, limit: int, cursor: int
    ) -> list[dict[str, str]]: ...
    async def banner(self, exhibition_id: UUID, path: str | None, *, logo: bool = False, widths: list[int] | None = None) -> str | None: ...
