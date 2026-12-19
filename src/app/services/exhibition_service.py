from typing import Any
from src.entities.dto.exhibition_leaderboard import ExhibitionLeaderboard
from uuid import UUID, uuid4

from src.entities.dto.exhibitions import (
    BannerUploadInput,
    LogoUploadInput,
    Exhibition,
    ExhibitionError,
    ExhibitionCreateInput,
    ExhibitionInput,
    ExhibitionPage,
    EligibleExhibitionPage,
    ReviewInput,
    WithdrawalReviewInput,
    SubmissionPage,
)
from src.entities.repositories.exhibitions import ExhibitionRepository
from src.entities.repositories.works import WorkMediaProcessor, WorkStorage


from src.entities.dto.exhibitions import SubmissionAttempt
from src.entities.dto.works import UpdateWorkRequest


class ExhibitionService:
    async def attempts(self, actor: UUID | None, exhibition: UUID, source: UUID, mine: bool) -> list[SubmissionAttempt]:
        user = await self.authorize(actor, "exhibitions.participate" if mine else "exhibitions.manage")
        return await self.repository.attempts(exhibition, source, user if mine else None)

    async def resubmit(self, actor: UUID | None, exhibition: UUID, source: UUID, data: UpdateWorkRequest) -> UUID:
        user = await self.authorize(actor, "exhibitions.participate")
        await self.authorize(user, "works.upload")
        return await self.repository.resubmit(exhibition, source, user, data)

    async def leaderboard(self, exhibition_id: UUID, limit: int, cursor: int, type_id: UUID | None = None) -> ExhibitionLeaderboard:
        exhibition = await self.get(exhibition_id)
        page = await self.repository.leaderboard(exhibition_id, limit, cursor, type_id)
        return ExhibitionLeaderboard(exhibition=exhibition, **page)

    async def pending_counts(self, actor: UUID | None) -> dict[str, Any]:
        await self.authorize(actor, "exhibitions.manage")
        return await self.repository.pending_counts()

    def __init__(
        self,
        repository: ExhibitionRepository,
        storage: WorkStorage,
        media: WorkMediaProcessor,
    ) -> None:
        self.repository, self.storage, self.media = repository, storage, media

    async def authorize(self, user_id: UUID | None, permission: str) -> UUID:
        if user_id is None:
            raise ExhibitionError(401, "Authentication is required.")
        if not await self.repository.allowed(user_id, permission):
            raise ExhibitionError(
                403, "You do not have permission to perform this action."
            )
        return user_id

    async def authorize_administrator(self, actor: UUID | None, action: str) -> UUID:
        permission = "exhibitions.delete" if action == "delete" else "exhibitions.manage"
        user = await self.authorize(actor, permission)
        if not await self.repository.is_administrator(user):
            raise ExhibitionError(403, f"Only administrators may {action} exhibitions.")
        return user

    async def list(
        self, limit: int, cursor: int, period: str = "all"
    ) -> ExhibitionPage:
        rows = await self.repository.list_exhibitions(limit + 1, cursor, period)
        return ExhibitionPage(
            items=rows[:limit],
            next_cursor=cursor + limit if len(rows) > limit else None,
        )

    async def get(self, exhibition_id: UUID) -> Exhibition:
        return await self.repository.get(exhibition_id)

    async def eligible(
        self,
        actor: UUID | None,
        limit: int,
        cursor: int,
        exhibition_id: UUID | None = None,
    ) -> EligibleExhibitionPage:
        user = await self.authorize(actor, "exhibitions.participate")
        rows = await self.repository.eligible(
            user, limit + 1, cursor, exhibition_id
        )
        mismatch = False
        if exhibition_id and not rows and cursor == 0:
            mismatch = await self.repository.college_mismatch(user, exhibition_id)
        return EligibleExhibitionPage(
            college_mismatch=mismatch,
            items=rows[:limit],
            next_cursor=cursor + limit if len(rows) > limit else None,
        )

    async def participation_blocks(
        self, actor: UUID | None, target: UUID, limit: int, cursor: int
    ) -> dict[str, object]:
        manager = await self.authorize_administrator(actor, "manage participant blocks across")
        if manager == target:
            raise ExhibitionError(403, "You cannot block yourself.")
        rows = await self.repository.participation_blocks(target, limit + 1, cursor)
        return {"items": rows[:limit], "next_cursor": cursor + limit if len(rows) > limit else None}

    async def blocks(
        self, actor: UUID | None, exhibition_id: UUID, limit: int, cursor: int
    ) -> dict[str, object]:
        await self.authorize(actor, "exhibitions.manage")
        await self.repository.get(exhibition_id)
        rows = await self.repository.blocks(exhibition_id, limit + 1, cursor)
        return {
            "items": rows[:limit],
            "next_cursor": cursor + limit if len(rows) > limit else None,
        }

    async def prepare_creation_logo(
        self, actor: UUID | None, data: LogoUploadInput
    ) -> dict[str, str]:
        user = await self.authorize(actor, "exhibitions.organize")
        extension = "png" if data.mime_type == "image/png" else "webp"
        path = f"{uuid4()}/logo/{user}.{extension}"
        url, token = await self.storage.create_signed_upload(path)
        return {"object_path": path, "upload_url": url, "upload_token": token}

    async def create(self, actor: UUID | None, data: ExhibitionCreateInput) -> Exhibition:
        user = await self.authorize(actor, "exhibitions.organize")
        path = data.logo_object_path
        identifier, _, _ = path.partition("/")
        try:
            exhibition_id = UUID(identifier)
        except ValueError as error:
            raise ExhibitionError(422, "Invalid exhibition logo upload.") from error
        if path not in {f"{exhibition_id}/logo/{user}.{ext}" for ext in ("png", "webp")}:
            raise ExhibitionError(422, "Invalid exhibition logo upload.")
        await self.media.validate_exhibition_logo(path)
        return await self.repository.save(user, data, None, new_id=exhibition_id, logo_path=path)

    async def save(
        self,
        actor: UUID | None,
        data: ExhibitionInput,
        exhibition_id: UUID | None = None,
    ) -> Exhibition:
        user = await self.authorize(actor, "exhibitions.organize")
        return await self.repository.save(user, data, exhibition_id)

    async def delete(self, actor: UUID | None, exhibition_id: UUID) -> None:
        manager = await self.authorize_administrator(actor, "delete")
        await self.repository.delete(exhibition_id, manager)

    async def submissions(
        self,
        actor: UUID | None,
        exhibition_id: UUID,
        scope: str,
        limit: int,
        cursor: int,
        status: str | None = None,
    ) -> SubmissionPage:
        reviewer = scope in ("manage", "history", "withdrawals")
        if reviewer:
            await self.authorize(actor, "exhibitions.manage")
        elif scope in ("mine", "current", "my_history"):
            actor = await self.authorize(actor, "exhibitions.participate")
        elif scope != "public":
            raise ExhibitionError(422, "Unknown submission list.")
        if scope == "current" and status not in (None, "pending", "approved", "withdrawal_pending"):
            raise ExhibitionError(422, "Select a current submission status.")
        if scope == "my_history" and status not in (
            None, "submission_approved", "submission_rejected", "withdrawal_approved",
            "withdrawal_rejected", "work_removed", "expired", "withdrawn",
        ):
            raise ExhibitionError(422, "Select a submission decision.")
        await self.repository.get(exhibition_id)
        rows = await self.repository.submissions(
            exhibition_id, actor, scope, limit + 1, cursor, status
        )
        counts = None
        if cursor == 0 and reviewer:
            counts = await self.repository.review_counts(exhibition_id)
        elif cursor == 0 and scope in ("current", "my_history") and actor is not None:
            counts = await self.repository.participant_counts(exhibition_id, actor)
        return SubmissionPage(
            counts=counts,
            items=rows[:limit],
            next_cursor=cursor + limit if len(rows) > limit else None,
        )

    async def remove_work(self, actor: UUID | None, exhibition_id: UUID, work_id: UUID, reason: str) -> None:
        manager = await self.authorize(actor, "exhibitions.remove_work")
        await self.repository.remove_work(exhibition_id, work_id, manager, reason)

    async def review(
        self,
        actor: UUID | None,
        exhibition_id: UUID,
        submission_id: UUID,
        data: ReviewInput,
    ) -> None:
        user = await self.authorize(actor, "exhibitions.manage")
        await self.repository.review(
            exhibition_id, submission_id, user, data.status, data.reason,
            delete_media=data.delete_media, allow_resubmission=data.allow_resubmission,
        )

    async def block(
        self, actor: UUID | None, exhibition_id: UUID, user_id: UUID, reason: str | None, level: str = "full",
        duration_hours: int | None = None,
    ) -> None:
        manager = await self.authorize(actor, "exhibitions.manage")
        if manager == user_id:
            raise ExhibitionError(409, "You cannot block yourself.")
        await self.repository.block(exhibition_id, user_id, manager, reason, level, duration_hours)

    async def withdraw(
        self,
        actor: UUID | None,
        exhibition_id: UUID,
        submission_id: UUID,
        reason: str | None,
    ) -> None:
        user = await self.authorize(actor, "exhibitions.participate")
        await self.repository.withdraw(exhibition_id, submission_id, user, reason)

    async def review_withdrawal(
        self,
        actor: UUID | None,
        exhibition_id: UUID,
        submission_id: UUID,
        data: WithdrawalReviewInput,
    ) -> None:
        manager = await self.authorize(actor, "exhibitions.manage")
        await self.repository.review_withdrawal(
            exhibition_id, submission_id, manager, data.status, data.reason
        )

    async def prepare_banner(
        self, actor: UUID | None, exhibition_id: UUID, data: BannerUploadInput | LogoUploadInput
    ) -> dict[str, str]:
        await self.authorize(actor, "exhibitions.organize")
        await self.repository.get(exhibition_id)
        extension = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[
            data.mime_type
        ]
        folder = f"{exhibition_id}/logo" if isinstance(data, LogoUploadInput) else str(exhibition_id)
        path = f"{folder}/{uuid4()}.{extension}"
        url, token = await self.storage.create_signed_upload(path)
        return {"object_path": path, "upload_url": url, "upload_token": token}

    async def complete_banner(
        self, actor: UUID | None, exhibition_id: UUID, path: str, *, logo: bool = False
    ) -> None:
        await self.authorize(actor, "exhibitions.organize")
        await self.repository.get(exhibition_id)
        prefix = f"{exhibition_id}/logo/" if logo else f"{exhibition_id}/"
        if (
            not path.startswith(prefix)
            or ".." in path
            or "/" in path.removeprefix(prefix)
        ):
            raise ExhibitionError(422, "Invalid banner path.")
        if logo:
            await self.media.validate_exhibition_logo(path)
            old = await self.repository.banner(exhibition_id, path, logo=True)
        else:
            media = await self.media.prepare(path)
            old = await self.repository.banner(exhibition_id, path, widths=[size.w for size in media.sizes])
        if old and old != path:
            await self.storage.delete_object(old)
