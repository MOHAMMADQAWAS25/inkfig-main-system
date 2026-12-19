from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from src.entities.dto.exhibition_leaderboard import ExhibitionLeaderboard
from src.app.services.exhibition_rating_service import ExhibitionRatingService
from src.entities.dto.exhibition_ratings import RatingInput, RatingState
from src.interface.dependencies.exhibition_ratings import get_exhibition_rating_service

from src.app.services.exhibition_service import ExhibitionService
from src.entities.dto.exhibitions import (
    BannerCompleteInput,
    BannerUploadInput,
    LogoUploadInput,
    BlockInput,
    Exhibition,
    ExhibitionInput,
    ExhibitionCreateInput,
    ExhibitionPage,
    EligibleExhibitionPage,
    ReviewInput,
    WithdrawalReviewInput,
    RemovalInput,
    SubmissionPage,
    WithdrawalInput,
)
from src.interface.dependencies.authentication import get_optional_user
from src.interface.dependencies.exhibitions import get_exhibition_service

from src.app.services.work_service import WorkService
from src.entities.dto.works import WorkResponse, UpdateWorkRequest
from src.entities.dto.exhibitions import SubmissionAttempt
from src.entities.exceptions.works import WorkNotFoundError
from src.interface.dependencies.works import get_work_service

router = APIRouter(prefix="/exhibitions", tags=["exhibitions"])
Service = Annotated[ExhibitionService, Depends(get_exhibition_service)]
Actor = Annotated[UUID | None, Depends(get_optional_user)]


@router.get("/{exhibition_id}/leaderboard", response_model=ExhibitionLeaderboard)
async def leaderboard(
    exhibition_id: UUID, service: Service, response: Response,
    limit: int = Query(20, ge=1, le=50),
    cursor: int = Query(0, ge=0, le=100000),
    type_id: UUID | None = None,
) -> ExhibitionLeaderboard:
    response.headers["Cache-Control"] = "no-store"
    return await service.leaderboard(exhibition_id, limit, cursor, type_id)


@router.get("", response_model=ExhibitionPage)
async def list_exhibitions(
    service: Service,
    limit: int = Query(20, ge=1, le=50),
    cursor: int = Query(0, ge=0, le=100000),
    period: Literal["all", "current", "upcoming", "past", "featured"] = "all",
) -> ExhibitionPage:
    return await service.list(limit, cursor, period)


@router.get("/eligible", response_model=EligibleExhibitionPage)
async def eligible_exhibitions(
    service: Service,
    actor: Actor,
    limit: int = Query(20, ge=1, le=50),
    cursor: int = Query(0, ge=0, le=100000),
    exhibition_id: UUID | None = None,
) -> EligibleExhibitionPage:
    return await service.eligible(actor, limit, cursor, exhibition_id)


@router.post("/logo-uploads")
async def prepare_creation_logo(
    data: LogoUploadInput, service: Service, actor: Actor
) -> dict[str, str]:
    return await service.prepare_creation_logo(actor, data)


@router.post("", response_model=Exhibition, status_code=201)
async def create_exhibition(
    data: ExhibitionCreateInput, service: Service, actor: Actor
) -> Exhibition:
    return await service.create(actor, data)


@router.get("/pending-counts")
async def pending_counts(service: Service, actor: Actor) -> dict[str, object]:
    return await service.pending_counts(actor)


@router.get("/participant-blocks/{user_id}")
async def participation_blocks(
    service: Service, actor: Actor, user_id: UUID, response: Response,
    limit: int = Query(20, ge=1, le=50), cursor: int = Query(0, ge=0, le=100000),
) -> dict[str, object]:
    response.headers["Cache-Control"] = "private, no-store"
    return await service.participation_blocks(actor, user_id, limit, cursor)


@router.get("/{exhibition_id}", response_model=Exhibition)
async def get_exhibition(exhibition_id: UUID, service: Service) -> Exhibition:
    return await service.get(exhibition_id)


@router.put("/{exhibition_id}", response_model=Exhibition)
async def edit_exhibition(
    exhibition_id: UUID, data: ExhibitionInput, service: Service, actor: Actor
) -> Exhibition:
    return await service.save(actor, data, exhibition_id)


@router.delete("/{exhibition_id}", status_code=204)
async def delete_exhibition(
    exhibition_id: UUID, service: Service, actor: Actor
) -> None:
    await service.delete(actor, exhibition_id)


@router.get("/{exhibition_id}/submissions", response_model=SubmissionPage)
async def submissions(
    response: Response,
    exhibition_id: UUID,
    service: Service,
    actor: Actor,
    scope: Literal["public", "mine", "current", "my_history", "manage", "history", "withdrawals"] = "public",
    status: Literal["pending", "approved", "rejected", "removed", "withdrawal_pending", "submission_approved",
                    "submission_rejected", "withdrawal_approved", "withdrawal_rejected",
                    "work_removed","expired", "withdrawn"] | None = None,
    limit: int = Query(20, ge=1, le=50),
    cursor: int = Query(0, ge=0, le=100000),
) -> SubmissionPage:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    return await service.submissions(actor, exhibition_id, scope, limit, cursor, status)


@router.get("/{exhibition_id}/submissions/{submission_id}/attempts")
async def submission_attempts(exhibition_id: UUID, submission_id: UUID, service: Service, actor: Actor,
                              response: Response, scope: Literal["mine", "manage"] = "mine") -> list[SubmissionAttempt]:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    return await service.attempts(actor, exhibition_id, submission_id, scope == "mine")


@router.post("/{exhibition_id}/submissions/{submission_id}/resubmit", status_code=201)
async def resubmit(exhibition_id: UUID, submission_id: UUID, data: UpdateWorkRequest,
                   service: Service, actor: Actor) -> dict[str, UUID]:
    return {"submission_id": await service.resubmit(actor, exhibition_id, submission_id, data)}


@router.get("/{exhibition_id}/submissions/{submission_id}/artwork", response_model=WorkResponse)
async def submission_artwork(
    exhibition_id: UUID,
    submission_id: UUID,
    response: Response,
    service: Service,
    works: Annotated[WorkService, Depends(get_work_service)],
    actor: Actor,
    scope: Literal["mine", "manage"] = "mine",
) -> WorkResponse:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    owner_only = scope == "mine"
    viewer = await service.authorize(actor, "exhibitions.participate" if owner_only else "exhibitions.manage")
    try:
        return await works.submission_preview(exhibition_id, submission_id, viewer, owner_only=owner_only)
    except WorkNotFoundError as error:
        raise HTTPException(404, "Submission not found.") from error


@router.get("/{exhibition_id}/works/{work_id}/rating", response_model=RatingState)
async def get_artwork_rating(exhibition_id: UUID, work_id: UUID, actor: Actor,
                             service: Annotated[ExhibitionRatingService, Depends(get_exhibition_rating_service)], response: Response) -> RatingState:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    return await service.get(exhibition_id, work_id, actor)


@router.put("/{exhibition_id}/works/{work_id}/rating", response_model=RatingState)
async def rate_artwork(exhibition_id: UUID, work_id: UUID, data: RatingInput, actor: Actor,
                       service: Annotated[ExhibitionRatingService, Depends(get_exhibition_rating_service)], response: Response) -> RatingState:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    return await service.change(exhibition_id, work_id, actor, data.score)


@router.delete("/{exhibition_id}/works/{work_id}/rating", response_model=RatingState)
async def remove_artwork_rating(exhibition_id: UUID, work_id: UUID, actor: Actor,
                               service: Annotated[ExhibitionRatingService, Depends(get_exhibition_rating_service)], response: Response) -> RatingState:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    return await service.change(exhibition_id, work_id, actor, None)


@router.patch("/{exhibition_id}/submissions/{submission_id}", status_code=204)
async def review(
    exhibition_id: UUID,
    submission_id: UUID,
    data: ReviewInput,
    service: Service,
    actor: Actor,
) -> None:
    await service.review(actor, exhibition_id, submission_id, data)


@router.post("/{exhibition_id}/works/{work_id}/remove", status_code=204)
async def remove_work(
    exhibition_id: UUID, work_id: UUID, data: RemovalInput, service: Service, actor: Actor
) -> None:
    await service.remove_work(actor, exhibition_id, work_id, data.reason)


@router.put("/{exhibition_id}/blocks/{user_id}", status_code=204)
async def block(
    exhibition_id: UUID, user_id: UUID, data: BlockInput, service: Service, actor: Actor
) -> None:
    await service.block(actor, exhibition_id, user_id, data.reason, data.level, data.duration_hours)


@router.post("/{exhibition_id}/submissions/{submission_id}/withdrawal", status_code=204)
async def withdraw(
    exhibition_id: UUID,
    submission_id: UUID,
    data: WithdrawalInput,
    service: Service,
    actor: Actor,
) -> None:
    await service.withdraw(actor, exhibition_id, submission_id, data.reason)


@router.patch(
    "/{exhibition_id}/submissions/{submission_id}/withdrawal", status_code=204
)
async def review_withdrawal(
    exhibition_id: UUID,
    submission_id: UUID,
    data: WithdrawalReviewInput,
    service: Service,
    actor: Actor,
) -> None:
    await service.review_withdrawal(actor, exhibition_id, submission_id, data)


@router.delete("/{exhibition_id}/blocks/{user_id}", status_code=204)
async def unblock(
    exhibition_id: UUID, user_id: UUID, service: Service, actor: Actor
) -> None:
    await service.block(actor, exhibition_id, user_id, None)


@router.get("/{exhibition_id}/blocks")
async def blocks(
    exhibition_id: UUID,
    service: Service,
    actor: Actor,
    limit: int = Query(20, ge=1, le=50),
    cursor: int = Query(0, ge=0, le=100000),
) -> dict[str, object]:
    return await service.blocks(actor, exhibition_id, limit, cursor)


@router.post("/{exhibition_id}/banner-uploads")
async def prepare_banner(
    exhibition_id: UUID, data: BannerUploadInput, service: Service, actor: Actor
) -> dict[str, str]:
    return await service.prepare_banner(actor, exhibition_id, data)


@router.post("/{exhibition_id}/banner-uploads/complete", status_code=204)
async def complete_banner(
    exhibition_id: UUID, data: BannerCompleteInput, service: Service, actor: Actor
) -> None:
    await service.complete_banner(actor, exhibition_id, data.object_path)


@router.post("/{exhibition_id}/logo-uploads")
async def prepare_logo(
    exhibition_id: UUID, data: LogoUploadInput, service: Service, actor: Actor
) -> dict[str, str]:
    return await service.prepare_banner(actor, exhibition_id, data)


@router.post("/{exhibition_id}/logo-uploads/complete", status_code=204)
async def complete_logo(
    exhibition_id: UUID, data: BannerCompleteInput, service: Service, actor: Actor
) -> None:
    await service.complete_banner(actor, exhibition_id, data.object_path, logo=True)
