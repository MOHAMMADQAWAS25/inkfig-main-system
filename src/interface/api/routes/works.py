import logging
from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import BackgroundTasks
from src.app.services.suggestions import Suggestions
from src.entities.repositories.suggestions import ManagedSuggestion, Suggestion, SuggestionAction
from src.interface.dependencies.suggestions import get_suggestions, limit_suggestions

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.db.postgres.session import get_database_session
from src.infrastructure.integrations.notification_realtime import publish_reports_changed
from src.entities.dto.content_review import ContentReviewCounts, ContentReviewDecision, ContentReviewPage, ContentReviewStatus
from src.app.services.related_artworks_service import RelatedArtworksService
from src.entities.dto.related_artworks import RelatedArtworksResponse
from src.interface.dependencies.works import get_related_artworks_service

from src.app.services.exhibition_service import ExhibitionService
from src.interface.dependencies.exhibitions import get_exhibition_service
from src.app.services.work_service import WorkService
from src.entities.dto.works import (
    CreateWorkUploadRequest,
    ModerateWorkDeletionRequest,
    GalleryWallWork,
    UpdateWorkRequest,
    WorkFeedResponse,
    WorkResponse,
    WorkSearchFeedResponse,
    WorkTypeResponse,
    CreateWorkTypeRequest,
    UpdateWorkTypeRequest,
    SaveWorkTypeGroupRequest,
    WorkTypeGroupResponse,
    WorkUploadResponse,
)
from src.entities.exceptions.works import (
    InvalidWorkVideoError,
    WorkVideoIndexUnavailableError,
    WorkVideoPosterRequiredError,
    StorageDeleteError,
    StorageUploadError,
    UnsupportedWorkFileError,
    WorkImageTooSmallError,
    PhotoPublicationInProgressError,
    VideoPublicationInProgressError,
    WorkNotFoundError,
    WorkSearchUnavailableError,
    WorkTypeNotFoundError,
    WorkTypeGroupNotFoundError,
    WorkTypeGroupNotEmptyError,
    WorkTypeGroupPermissionError,
)
from src.interface.dependencies.authentication import (
    AuthenticatedPrincipal,
    get_current_user,
    get_optional_principal,
    get_optional_user,
    require_permission,
    require_explicit_permission,
)
from src.app.services.media_jobs import PublicationJobs
from src.interface.dependencies.works import get_publication_jobs, get_work_service

router = APIRouter(prefix="/works", tags=["works"])


@router.get("/content-review/pending-count")
async def pending_content_review_count(
    response: Response,
    service: Annotated[WorkService, Depends(get_work_service)],
    moderator: Annotated[UUID, Depends(require_permission("reports.manage"))],
) -> ContentReviewCounts:
    response.headers["Cache-Control"] = "private, no-store"
    return await service.count_content_reviews()


@router.get("/content-review", response_model=ContentReviewPage)
async def content_review_queue(
    response: Response,
    service: Annotated[WorkService, Depends(get_work_service)],
    moderator: Annotated[UUID, Depends(require_permission("reports.manage"))],
    status: ContentReviewStatus = "pending",
    limit: int = Query(25, ge=1, le=25),
    cursor: int = Query(0, ge=0),
) -> ContentReviewPage:
    response.headers["Cache-Control"] = "private, no-store"
    return await service.content_review_queue(status, limit, cursor)


@router.get("/content-review/{work_id}/thumbnail", response_class=Response)
async def content_review_thumbnail(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    moderator: Annotated[UUID, Depends(require_permission("reports.manage"))],
) -> Response:
    headers = {"Cache-Control": "private, no-store"}
    try:
        image = await service.content_review_thumbnail(work_id)
    except WorkNotFoundError as error:
        raise HTTPException(404, "Pending content review not found.", headers=headers) from error
    except (StorageUploadError, UnsupportedWorkFileError) as error:
        raise HTTPException(503, "Review thumbnail unavailable.", headers=headers) from error
    return Response(image, media_type="image/webp", headers=headers)


@router.patch("/content-review/{work_id}", status_code=204)
async def decide_content_review(
    work_id: UUID,
    decision: ContentReviewDecision,
    service: Annotated[WorkService, Depends(get_work_service)],
    moderator: Annotated[UUID, Depends(require_permission("reports.manage"))],
) -> None:
    try:
        await service.decide_content_review(work_id, moderator, decision.status)
    except WorkNotFoundError as error:
        raise HTTPException(404, "Pending content review not found.") from error
    except (StorageDeleteError, StorageUploadError) as error:
        raise HTTPException(503, "The review could not be completed. Please retry.") from error


@router.get("/{work_id}/original-download")
async def original_download(
    work_id: UUID,
    response: Response,
    service: Annotated[WorkService, Depends(get_work_service)],
    owner: Annotated[UUID, Depends(get_current_user)],
) -> dict[str, str]:
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return {"download_url": await service.original_download(work_id, owner)}
    except WorkNotFoundError as error:
        raise HTTPException(404, "Work not found.") from error
    except StorageUploadError as error:
        raise HTTPException(503, "Original artwork download is temporarily unavailable.") from error


@router.get("/{work_id}/related", response_model=RelatedArtworksResponse)
async def related_artworks(
    work_id: UUID,
    response: Response,
    service: Annotated[RelatedArtworksService, Depends(get_related_artworks_service)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    limit: int = Query(20, ge=1, le=50),
    cursor: str | None = Query(default=None, max_length=512),
) -> RelatedArtworksResponse:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    try:
        return await service.get(work_id, viewer, limit, cursor)
    except WorkNotFoundError as error:
        raise HTTPException(404, "Work not found.") from error
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/types", response_model=list[WorkTypeResponse])
async def list_types(
    service: Annotated[WorkService, Depends(get_work_service)],
    feed_only: bool = False,
) -> list[WorkTypeResponse]:
    return await service.list_types(feed_only=feed_only)


@router.post("/types", response_model=WorkTypeResponse, status_code=201)
async def create_type(
    data: CreateWorkTypeRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    actor: Annotated[UUID, Depends(require_permission("work_types.create"))],
    group_manager: Annotated[UUID, Depends(require_permission("work_type_groups.manage"))],
) -> WorkTypeResponse:
    try:
        return await service.create_type(data)
    except WorkTypeGroupNotFoundError as error:
        raise HTTPException(404, "Artwork category group not found.") from error


@router.get("/types/groups", response_model=list[WorkTypeGroupResponse])
async def list_type_groups(
    service: Annotated[WorkService, Depends(get_work_service)],
) -> list[WorkTypeGroupResponse]:
    return await service.list_type_groups()


@router.post("/types/groups", response_model=WorkTypeGroupResponse, status_code=201)
async def create_type_group(
    data: SaveWorkTypeGroupRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    actor: Annotated[UUID, Depends(require_permission("work_type_groups.manage"))],
) -> WorkTypeGroupResponse:
    return await service.save_type_group(None, data)


@router.patch("/types/groups/{group_id}", response_model=WorkTypeGroupResponse)
async def update_type_group(
    group_id: UUID,
    data: SaveWorkTypeGroupRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    actor: Annotated[UUID, Depends(require_permission("work_type_groups.manage"))],
) -> WorkTypeGroupResponse:
    try:
        return await service.save_type_group(group_id, data)
    except WorkTypeGroupNotFoundError as error:
        raise HTTPException(404, "Artwork category group not found.") from error


@router.delete("/types/groups/{group_id}", status_code=204)
async def delete_type_group(
    group_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    actor: Annotated[UUID, Depends(require_permission("work_type_groups.manage"))],
) -> None:
    try:
        await service.delete_type_group(group_id)
    except WorkTypeGroupNotFoundError as error:
        raise HTTPException(404, "Artwork category group not found.") from error
    except WorkTypeGroupNotEmptyError as error:
        raise HTTPException(409, "This group still contains active or archived categories and cannot be deleted.") from error


@router.patch("/types/{type_id}", response_model=WorkTypeResponse)
async def update_type(
    type_id: UUID,
    data: UpdateWorkTypeRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    actor: Annotated[UUID, Depends(require_permission("work_types.edit"))],
    principal: Annotated[AuthenticatedPrincipal | None, Depends(get_optional_principal)],
) -> WorkTypeResponse:
    can_move = principal is not None and bool({"work_type_groups.manage", "system.manage"} & principal.permissions)
    try:
        updated = await service.update_type(type_id, data, can_move)
    except WorkTypeGroupNotFoundError as error:
        raise HTTPException(404, "Artwork category group not found.") from error
    except WorkTypeGroupPermissionError as error:
        raise HTTPException(403, "You do not have permission to change the category group.") from error
    if updated is None:
        raise HTTPException(404, "Artwork category not found.")
    return updated


@router.delete("/types/{type_id}", status_code=204)
async def delete_type(
    type_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    actor: Annotated[UUID, Depends(require_permission("work_types.delete"))],
) -> None:
    if not await service.delete_type(type_id):
        raise HTTPException(404, "Artwork category not found.")


@router.get("", response_model=WorkFeedResponse)
async def feed(
    service: Annotated[WorkService, Depends(get_work_service)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    limit: int = Query(20, ge=1, le=50),
    before: datetime | None = None,
    type_code: str | None = Query(default=None, min_length=1, max_length=64),
    type_id: UUID | None = None,
    group_id: UUID | None = None,
    owner_user_id: UUID | None = None,
) -> WorkFeedResponse:
    return await service.feed(viewer, limit, before, f"id:{type_id}" if type_id else f"group:{group_id}" if group_id else type_code, owner_user_id)


@router.get("/most-liked", response_model=list[GalleryWallWork])
async def most_liked(
    service: Annotated[WorkService, Depends(get_work_service)],
    response: Response,
) -> list[GalleryWallWork]:
    response.headers["Cache-Control"] = "private, no-store"
    return await service.gallery_wall()


async def suggestion_admin(
    principal: Annotated[AuthenticatedPrincipal | None, Depends(get_optional_principal)],
) -> UUID:
    if not principal:
        raise HTTPException(401, "Authentication is required.")
    if principal.role not in ("admin", "system_administrator"):
        raise HTTPException(403, "Only administrators can manage shared suggestions.")
    return principal.user_id


@router.get("/suggestions/manage", dependencies=[Depends(suggestion_admin)])
async def suggestion_catalog(
    response: Response, suggestions: Annotated[Suggestions, Depends(get_suggestions)],
) -> list[ManagedSuggestion]:
    response.headers["Cache-Control"] = "private, no-store"
    return await suggestions.catalog()


@router.post("/suggestions/manage", dependencies=[Depends(suggestion_admin)])
async def manage_suggestion(
    action: SuggestionAction, suggestions: Annotated[Suggestions, Depends(get_suggestions)],
) -> dict[str, bool]:
    if not await suggestions.manage(action):
        raise HTTPException(422, "Check the phrase and its source tag.")
    return {"ok": True}


@router.get("/suggestions", dependencies=[Depends(limit_suggestions)])
async def autocomplete(
    response: Response,
    suggestions: Annotated[Suggestions, Depends(get_suggestions)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    query: str = Query(min_length=2, max_length=60),
    type_code: str | None = Query(default=None, min_length=1, max_length=64),
    type_id: UUID | None = None,
    group_id: UUID | None = None,
    owner_user_id: UUID | None = None,
) -> list[Suggestion]:
    response.headers["Cache-Control"] = "private, no-store"
    category = f"id:{type_id}" if type_id else f"group:{group_id}" if group_id else type_code
    try:
        return await suggestions.lookup(query, viewer, category, owner_user_id)
    except TimeoutError as error:
        raise HTTPException(503, "Suggestions are temporarily unavailable.") from error


@router.post("/suggestions/engagement", dependencies=[Depends(limit_suggestions)])
async def suggestion_engagement(
    receipt: UUID,
    suggestions: Annotated[Suggestions, Depends(get_suggestions)],
) -> dict[str, bool]:
    await suggestions.engage(receipt)
    return {"ok": True}


@router.get("/search", response_model=WorkSearchFeedResponse)
async def search(
    background: BackgroundTasks,
    suggestions: Annotated[Suggestions, Depends(get_suggestions)],
    service: Annotated[WorkService, Depends(get_work_service)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    query: str = Query(min_length=1, max_length=60),
    limit: int = Query(20, ge=1, le=50),
    type_code: str | None = Query(default=None, min_length=1, max_length=64),
    type_id: UUID | None = None,
    group_id: UUID | None = None,
    cursor: int = Query(0, ge=0, le=10_000),
    owner_user_id: UUID | None = None,
) -> WorkSearchFeedResponse:
    query = query.strip()
    if not query:
        raise HTTPException(422, "Search query must contain 1 to 60 characters.")
    try:
        result = await service.search(
            query, viewer, limit, f"id:{type_id}" if type_id else f"group:{group_id}" if group_id else type_code, cursor, owner_user_id
        )
        if len(query) >= 3 and viewer and cursor == 0 and not (type_id or type_code or group_id or owner_user_id):
            receipt = uuid4()
            if result.items:
                result.search_receipt = receipt
            background.add_task(suggestions.record, query, receipt, bool(result.items), viewer,
                                [item.work_id for item in result.items])
        return result
    except WorkSearchUnavailableError as error:
        raise HTTPException(
            503, "Semantic artwork search is temporarily unavailable."
        ) from error


@router.get("/me", response_model=WorkFeedResponse)
async def my_works(
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("profile.read_own"))],
    limit: int = Query(50, ge=1, le=50),
    before: datetime | None = None,
) -> WorkFeedResponse:
    return await service.profile_feed(user, limit, before)


@router.get("/likes", response_model=WorkFeedResponse)
async def liked_works(
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("profile.read_own"))],
    limit: int = Query(50, ge=1, le=50),
    before: datetime | None = None,
) -> WorkFeedResponse:
    return await service.profile_feed(user, limit, before, liked=True)


@router.get("/saves", response_model=WorkFeedResponse)
async def saved_works(
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("profile.read_own"))],
    limit: int = Query(50, ge=1, le=50),
    before: datetime | None = None,
) -> WorkFeedResponse:
    return await service.profile_feed(user, limit, before, saved=True)


@router.get("/users/{user_id}", response_model=WorkFeedResponse)
async def user_works(
    user_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    limit: int = Query(50, ge=1, le=50),
    before: datetime | None = None,
) -> WorkFeedResponse:
    return await service.public_profile_feed(user_id, viewer, limit, before)


@router.get("/{work_id}", response_model=WorkResponse)
async def get_work(
    work_id: UUID,
    response: Response,
    service: Annotated[WorkService, Depends(get_work_service)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    exhibition_id: UUID | None = None,
) -> WorkResponse:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    try:
        if exhibition_id is not None:
            return await service.get_published(work_id, viewer, exhibition_id)
        return await service.get_published(work_id, viewer)
    except WorkNotFoundError as error:
        raise HTTPException(404, "The requested work was not found.") from error


@router.post("/uploads", response_model=WorkUploadResponse, status_code=201)
async def prepare_upload(
    request: CreateWorkUploadRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_explicit_permission("works.upload"))],
) -> WorkUploadResponse:
    try:
        return await service.prepare_upload(user, request)
    except WorkNotFoundError as e:
        raise HTTPException(404, "Work not found.") from e
    except WorkTypeNotFoundError as e:
        raise HTTPException(422, "The selected work type is unavailable.") from e
    except InvalidWorkVideoError as e:
        logging.getLogger(__name__).warning("Video validation rejected stage=prepare_upload reason=%s", e)
        raise HTTPException(422, "The uploaded video must fit within 6 MiB.") from e
    except WorkVideoPosterRequiredError as e:
        raise HTTPException(422, "Choose a thumbnail and upload the video again.") from e
    except UnsupportedWorkFileError as e:
        raise HTTPException(
            422, "Only JPEG, PNG, WebP, and GIF images are supported."
        ) from e
    except StorageUploadError as e:
        raise HTTPException(503, "Image storage is temporarily unavailable.") from e


@router.get("/{work_id}/publication")
async def publication_status(
    work_id: UUID,
    user: Annotated[UUID, Depends(require_explicit_permission("works.upload"))],
    jobs: Annotated[PublicationJobs | None, Depends(get_publication_jobs)],
) -> JSONResponse:
    job = await jobs.store.status(work_id, user) if jobs else None
    headers = {"Cache-Control": "private, no-store"}
    if not job:
        raise HTTPException(404, "Work not found.", headers=headers)
    if job.state == "failed":
        raise HTTPException(job.error_status or 503, job.error_detail, headers=headers)
    return JSONResponse({"status": job.state}, headers=headers)


@router.post("/{work_id}/publish", status_code=204, response_model=None)
async def publish(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_explicit_permission("works.upload"))],
    jobs: Annotated[PublicationJobs | None, Depends(get_publication_jobs)],
    background: bool = False,
) -> Response | None:
    try:
        if background and jobs:
            job = await jobs.submit(work_id, user)
            if job.state == "published":
                return None
            return JSONResponse({"status": job.state}, status_code=202,
                                headers={"Cache-Control": "private, no-store"})
        state = await service.publish(work_id, user)
        if state == "pending_review":
            return JSONResponse({"status": state}, status_code=202, headers={"Cache-Control": "private, no-store"})
        return None
    except PhotoPublicationInProgressError as e:
        raise HTTPException(409, "Photo publication is in progress.") from e
    except VideoPublicationInProgressError as e:
        raise HTTPException(409, "Video publication is in progress.") from e
    except WorkNotFoundError as e:
        raise HTTPException(404, "Work not found.") from e
    except InvalidWorkVideoError as e:
        logging.getLogger(__name__).warning("Video validation rejected stage=publish work_id=%s reason=%s", work_id, e)
        raise HTTPException(422, "Invalid video. Use a supported MP4 or WebM clip of 1 to 20 seconds and up to 6 MiB.") from e
    except WorkVideoIndexUnavailableError as e:
        raise HTTPException(503, "Video indexing is temporarily unavailable. Please retry publishing.") from e
    except WorkImageTooSmallError as e:
        raise HTTPException(
            422, "Artwork images must be at least 200 pixels wide and 300 pixels tall."
        ) from e
    except UnsupportedWorkFileError as e:
        raise HTTPException(
            422, "Invalid image or image exceeds the pixel limit."
        ) from e
    except StorageUploadError as e:
        raise HTTPException(
            503, "Image preparation is temporarily unavailable. Please retry."
        ) from e


@router.put("/{work_id}/like", status_code=204)
async def like(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("works.like"))],
) -> None:
    try:
        await service.like(work_id, user, True)
    except WorkNotFoundError as e:
        raise HTTPException(404, "Work not found.") from e


@router.delete("/{work_id}/like", status_code=204)
async def unlike(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("works.like"))],
) -> None:
    try:
        await service.like(work_id, user, False)
    except WorkNotFoundError as e:
        raise HTTPException(404, "Work not found.") from e


@router.put("/{work_id}/save", status_code=204)
async def save(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("works.save"))],
) -> None:
    try:
        await service.save(work_id, user, True)
    except WorkNotFoundError as e:
        raise HTTPException(404, "Work not found.") from e


@router.delete("/{work_id}/save", status_code=204)
async def unsave(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_permission("works.save"))],
) -> None:
    try:
        await service.save(work_id, user, False)
    except WorkNotFoundError as e:
        raise HTTPException(404, "Work not found.") from e


@router.patch("/{work_id}", status_code=204)
async def update_work(
    work_id: UUID,
    request: UpdateWorkRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_explicit_permission(
        "works.edit_own", "works.edit_any", "exhibition_works.edit", "exhibition_works.edit_any",
    ))],
    pending_submission_id: UUID | None = None,
) -> None:
    try:
        await service.update(work_id, user, request, pending_submission_id=pending_submission_id)
    except WorkTypeNotFoundError as error:
        raise HTTPException(422, "The selected work type is unavailable.") from error
    except WorkNotFoundError as error:
        raise HTTPException(404, "Work not found.") from error


@router.delete("/{work_id}", status_code=204)
async def delete_work(
    work_id: UUID,
    service: Annotated[WorkService, Depends(get_work_service)],
    user: Annotated[UUID, Depends(require_explicit_permission("works.delete_own"))],
) -> None:
    try:
        await service.delete(work_id, user)
    except WorkNotFoundError as error:
        raise HTTPException(404, "Work not found.") from error
    except StorageDeleteError as error:
        raise HTTPException(
            503, "Artwork removal is incomplete. Private backup or cache purge could not be verified."
        ) from error


@router.delete("/{work_id}/moderation", status_code=204)
async def delete_work_as_moderator(
    work_id: UUID,
    request: ModerateWorkDeletionRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    moderator: Annotated[UUID, Depends(require_permission("works.delete_any"))],
) -> None:
    try:
        await service.delete_as_moderator(work_id, moderator, request)
    except WorkNotFoundError as error:
        raise HTTPException(404, "Work not found.") from error
    except StorageDeleteError as error:
        raise HTTPException(
            503, "Artwork removal is incomplete. Private backup or cache purge could not be verified."
        ) from error


@router.post("/reports/{report_id}/delete-artwork", status_code=204)
async def delete_reported_work(
    report_id: UUID,
    request: ModerateWorkDeletionRequest,
    service: Annotated[WorkService, Depends(get_work_service)],
    session: Annotated[AsyncSession, Depends(get_database_session)],
    moderator: Annotated[UUID, Depends(require_permission("works.delete_any"))],
    reviewer: Annotated[UUID, Depends(require_permission("reports.manage"))],
) -> None:
    # Lock the work before the report. Two reports for one work can be handled concurrently.
    await session.execute(text("""
        select w.work_id from works w join content_reports r on w.work_id=r.target_work_id
        where r.report_id=:id and w.owner_user_id=r.target_user_id for update of w
    """), {"id": report_id})
    work_id = await session.scalar(text("""
        select inkfig_internal.take_report_action(:id,:moderator,'post_deleted',:reason)
    """), {"id": report_id, "moderator": moderator, "reason": request.reason})
    if work_id is None:
        raise HTTPException(409, "This report has changed. Refresh and try again.")
    # The work deletion commits this report update with the deletion and notification.
    try:
        await delete_work_as_moderator(work_id, request, service, moderator)
    except HTTPException as error:
        if error.status_code == 404:
            raise HTTPException(409, "This report has changed. Refresh and try again.") from error
        raise
    await notify_report_reviewers(session)


@router.post("/reports/{report_id}/remove-exhibition-work", status_code=204)
async def remove_reported_exhibition_work(
    report_id: UUID,
    exhibition_id: UUID,
    request: ModerateWorkDeletionRequest,
    service: Annotated[ExhibitionService, Depends(get_exhibition_service)],
    session: Annotated[AsyncSession, Depends(get_database_session)],
    moderator: Annotated[UUID, Depends(require_permission("exhibitions.remove_work"))],
    reviewer: Annotated[UUID, Depends(require_permission("reports.manage"))],
) -> None:
    work_id = await session.scalar(text("""
        select s.work_id from exhibitions e join exhibition_submissions s using(exhibition_id)
        join content_reports r on r.target_work_id=s.work_id and r.target_user_id=s.user_id
        where r.report_id=:id and e.exhibition_id=:exhibition and s.status='approved'
            and e.event_at<=statement_timestamp()
        for update of e,s
    """), {"id": report_id, "exhibition": exhibition_id})
    if work_id is None or work_id != await session.scalar(text("""
        select inkfig_internal.take_report_action(:id,:actor,'exhibition_removed',:reason,null,:exhibition)
    """), {"id": report_id, "actor": moderator, "reason": request.reason, "exhibition": exhibition_id}):
        raise HTTPException(409, "This report has changed. Refresh and try again.")
    await service.remove_work(moderator, exhibition_id, work_id, request.reason)
    await notify_report_reviewers(session)


async def notify_report_reviewers(session: AsyncSession) -> None:
    try:
        await publish_reports_changed(session)
    except Exception:
        await session.rollback()
        logging.getLogger(__name__).exception("Report live delivery failed after content removal")
