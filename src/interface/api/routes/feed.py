from src.entities.dto.engagement import FeedFeedback, Observations
from src.app.services.engagement import EngagementService
from src.interface.dependencies.authentication import get_current_user
from src.interface.dependencies.works import get_engagement_service
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from src.app.services.feed_cursor import InvalidFeedCursorError
from src.app.services.personalized_feed import FeedSessionExpiredError
from src.app.services.work_service import WorkService
from src.entities.dto.feed import InfiniteFeedResponse
from src.interface.dependencies.authentication import get_optional_user
from src.interface.dependencies.works import get_work_service

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("", response_model=InfiniteFeedResponse)
async def infinite_feed(
    response: Response,
    service: Annotated[WorkService, Depends(get_work_service)],
    viewer: Annotated[UUID | None, Depends(get_optional_user)],
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=50),
    type_code: str | None = Query(default=None, min_length=1, max_length=64),
    type_id: UUID | None = None,
    group_id: UUID | None = None,
    owner_user_id: UUID | None = None,
) -> InfiniteFeedResponse:
    # Personalized interaction state must never enter shared/CDN caches.
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie, Authorization"
    try:
        return await service.infinite_feed(
            viewer, limit, cursor, f"id:{type_id}" if type_id else f"group:{group_id}" if group_id else type_code, owner_user_id
        )
    except FeedSessionExpiredError as error:
        raise HTTPException(409, str(error)) from error
    except InvalidFeedCursorError as error:
        raise HTTPException(400, str(error)) from error


@router.post("/engagement", status_code=204)
async def observe(
    body: Observations,
    viewer: Annotated[UUID, Depends(get_current_user)],
    service: Annotated[EngagementService, Depends(get_engagement_service)],
) -> Response:
    if body.viewer_id != viewer:
        raise HTTPException(403, "The active account changed.")
    await service.observe(viewer, body.events)
    return Response(status_code=204, headers={"Cache-Control": "private, no-store"})


@router.post("/feedback/{work_id}", status_code=204)
async def feedback(
    work_id: UUID,
    body: FeedFeedback,
    viewer: Annotated[UUID, Depends(get_current_user)],
    service: Annotated[EngagementService, Depends(get_engagement_service)],
) -> Response:
    if body.viewer_id != viewer:
        raise HTTPException(403, "The active account changed.")
    if not await service.feedback(viewer, work_id, body.hidden):
        raise HTTPException(404, "Artwork unavailable.")
    return Response(status_code=204, headers={"Cache-Control": "private, no-store"})
