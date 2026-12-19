from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from pydantic import ValidationError

from src.app.services.engagement import EngagementService, measure, ViewSignal
from src.app.services.personalized_feed import mix_candidates, CARD_ORDER
from src.entities.dto.engagement import Observation, Observations
from src.entities.repositories.personalized_feed import CandidateInfo, FeedCandidates

VIEWER = UUID(int=900)
WORK = UUID(int=1)


def test_views_are_bounded_and_ignore_wrong_kind_and_missing_duration() -> None:
    photo = Observation(work_id=WORK, kind="photo", duration_ms=60000)
    video = Observation(work_id=WORK, kind="video", duration_ms=20000)
    assert measure(photo, False, None) == ViewSignal(WORK, 30000, 0.5)
    assert measure(video, True, 18000) == ViewSignal(WORK, 18000, 0.75)
    assert measure(video, True, 40000) == ViewSignal(WORK, 20000, 0.375)
    assert measure(video, True, None) is None
    assert measure(video, False, None) is None
    assert measure(photo, True, 50000) is None
    assert measure(Observation(work_id=WORK, kind="seen"), False, None) == ViewSignal(WORK, 0, 0)
    assert measure(Observation(work_id=WORK, kind="photo", duration_ms=2999), False, None) is None
    assert measure(Observation(work_id=WORK, kind="video", duration_ms=1000), True, 1000) == ViewSignal(WORK, 1000, 0.15)


def test_batch_rejects_oversize_negative_and_forged_points() -> None:
    event = Observation(work_id=WORK, kind="seen")
    for batch in ([], [event] * 41):
        with pytest.raises(ValidationError):
            Observations(viewer_id=VIEWER, events=batch)
    for bad in ({"duration_ms": -1}, {"score": 30}, {"duration_ms": 0.1}):
        with pytest.raises(ValidationError):
            Observation.model_validate({"work_id": WORK, "kind": "photo", **bad})


@pytest.mark.asyncio
async def test_repeated_observations_keep_best_and_skip_ineligible() -> None:
    store = AsyncMock()
    store.eligible_media.return_value = {WORK: (False, None)}
    await EngagementService(store).observe(VIEWER, [
        Observation(work_id=WORK, kind="photo", duration_ms=30000),
        Observation(work_id=WORK, kind="seen"),
        Observation(work_id=UUID(int=2), kind="photo", duration_ms=30000),
        Observation(work_id=WORK, kind="photo", duration_ms=4000),
    ])
    store.record.assert_awaited_once_with(VIEWER, [ViewSignal(WORK, 30000, 0.5)])


def test_diverse_page_preserves_sources_hides_repeats_and_explores() -> None:
    following = [UUID(int=i) for i in range(1, 9)]
    interests = [UUID(int=i) for i in range(10, 41)]
    recent = [UUID(int=i) for i in range(41, 60)]
    info = {w: CandidateInfo(UUID(int=w.int % 5 + 100), 0, str(w.int % 4), 3, False)
            for w in following + interests + recent}
    info[recent[-1]] = CandidateInfo(UUID(int=110), 0, None, 0, False)
    info[following[0]] = CandidateInfo(UUID(int=111), 1, None, 0, False)
    info[interests[0]] = CandidateInfo(UUID(int=111), 2, None, 0, False)
    pools = FeedCandidates(following, interests, recent, info)
    order = mix_candidates(pools)
    assert order == mix_candidates(pools)
    page = order[:20]
    assert len(order) == len(set(order)) == len(info)
    assert following[0] not in page and interests[0] not in page
    assert recent[-1] in page
    for slot, work in zip(CARD_ORDER, page):
        assert work in {"following": following, "interests": interests, "recent": recent}[slot]


def test_overlapping_sources_and_one_artist_can_still_fill_two_pages() -> None:
    works = [UUID(int=i) for i in range(40)]
    info = {w: CandidateInfo(VIEWER, 0, None, 0, False) for w in works}
    ranked = mix_candidates(FeedCandidates(works[:12], works[:30], works, info))
    assert len(ranked) == len(set(ranked)) == 40


def test_http_requires_authentication_and_matches_cookie_to_queued_account() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.interface.api.routes.feed import router
    from src.interface.dependencies.authentication import get_current_user, get_optional_principal
    from src.interface.dependencies.works import get_engagement_service

    app = FastAPI()
    app.include_router(router)
    service = AsyncMock()
    app.dependency_overrides[get_engagement_service] = lambda: service
    client = TestClient(app)
    body = {"viewer_id": str(VIEWER), "events": [{"work_id": str(WORK), "kind": "seen"}]}
    app.dependency_overrides[get_optional_principal] = lambda: None
    assert client.post("/feed/engagement", json=body).status_code == 401
    app.dependency_overrides[get_current_user] = lambda: UUID(int=93)
    assert client.post("/feed/engagement", json=body).status_code == 403
    feedback = {"viewer_id": str(VIEWER), "hidden": True}
    assert client.post(f"/feed/feedback/{WORK}", json=feedback).status_code == 403
    service.observe.assert_not_awaited()
    service.feedback.assert_not_awaited()
    app.dependency_overrides[get_current_user] = lambda: VIEWER
    response = client.post("/feed/engagement", json=body)
    assert response.status_code == 204 and "no-store" in response.headers["cache-control"]
    service.observe.assert_awaited_once()
    service.feedback.return_value = False
    assert client.post(f"/feed/feedback/{WORK}", json=feedback).status_code == 404
    service.feedback.return_value = True
    assert client.post(f"/feed/feedback/{WORK}", json=feedback).status_code == 204
