from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from src.app.services.personalized_feed import (
    CARD_ORDER, FeedSessionExpiredError, PersonalizedHomeFeed, mix_candidates,
)
from src.entities.dto.feed import FeedCardResponse, FeedPosition
from src.entities.repositories.personalized_feed import FeedCandidates, HomeFeedSnapshot


def ids(start: int, size: int) -> list[UUID]:
    return [UUID(int=i) for i in range(start, start + size)]


def test_home_interleaves_in_order_and_reserves_followed_artists() -> None:
    streams = {"following": ids(1, 8), "interests": ids(20, 26), "recent": ids(60, 6)}
    wanted = {key: iter(values) for key, values in streams.items()}
    assert [CARD_ORDER.count(group) for group in ("interests", "following", "recent")] == [13, 4, 3]
    assert mix_candidates(FeedCandidates(
        streams["following"], streams["following"][:4] + streams["interests"][:13]
        + streams["following"][4:] + streams["interests"][13:], streams["recent"],
    )) == [next(wanted[key]) for key in CARD_ORDER * 2]


def test_short_following_list_fills_slots_in_interest_rank_order() -> None:
    following, interests, recent = ids(1, 2), ids(20, 15), ids(60, 3)
    actual = mix_candidates(FeedCandidates(following, interests, recent))
    assert actual[:3] == [interests[0], following[0], interests[1]]
    assert [work for work in actual if work in interests] == interests
    assert len(set(actual)) == len(actual) == 20


def test_short_interest_list_fills_slots_with_recent_works() -> None:
    following, interests, recent = ids(1, 4), ids(20, 10), ids(60, 6)
    actual = mix_candidates(FeedCandidates(following, interests, recent))
    assert len(set(actual)) == 20
    for group in (following, interests, recent):
        assert [work for work in actual if work in group] == group


@pytest.mark.asyncio
async def test_snapshot_keeps_order_skips_removed_works_and_continues_tail() -> None:
    viewer, snapshot_id = ids(1, 2)
    one, removed, three, four, five = ids(3, 5)
    now = datetime.now(UTC)
    snapshot = HomeFeedSnapshot(snapshot_id, now, [one, removed, three])
    preview = AsyncMock()
    preview.get_snapshot.return_value = snapshot
    preview.cards.return_value = [
        FeedCardResponse.model_construct(work_id=one, created_at=now),
        FeedCardResponse.model_construct(work_id=three, created_at=now),
    ]
    preview.tail.side_effect = [
        [FeedCardResponse.model_construct(work_id=four, created_at=now)],
        [FeedCardResponse.model_construct(work_id=four, created_at=now),
         FeedCardResponse.model_construct(work_id=five, created_at=now)],
        [FeedCardResponse.model_construct(work_id=five, created_at=now)],
    ]
    service = PersonalizedHomeFeed(preview)
    page_one = await service.page(viewer, None, 2, f"personal.{snapshot_id}.0")
    assert page_one is not None
    assert [card.work_id for card in page_one.items] == [one, three]
    assert page_one.next_cursor == f"personal.{snapshot_id}.3"
    page_two = await service.page(viewer, None, 1, page_one.next_cursor)
    assert page_two is not None
    assert [card.work_id for card in page_two.items] == [four]
    assert page_two.next_cursor is not None
    page_three = await service.page(viewer, None, 1, page_two.next_cursor)
    assert page_three is not None
    assert [card.work_id for card in page_three.items] == [five]
    assert page_three.next_cursor is None
    preview.tail.assert_awaited_with(viewer, None, snapshot, FeedPosition(now, four), 2)


@pytest.mark.asyncio
async def test_no_signals_use_chronological_feed_and_missing_session_expires() -> None:
    viewer, snapshot_id = ids(1, 2)
    repository = AsyncMock()
    repository.candidates.return_value = FeedCandidates([], [], ids(3, 20))
    service = PersonalizedHomeFeed(repository)
    assert await service.page(viewer, None, 20, None) is None
    repository.save_snapshot.assert_not_called()
    repository.get_snapshot.return_value = None
    with pytest.raises(FeedSessionExpiredError):
        await service.page(viewer, "digital-art", 20, f"personal.{snapshot_id}.0")
    repository.get_snapshot.assert_awaited_once_with(viewer, "digital-art", snapshot_id)
