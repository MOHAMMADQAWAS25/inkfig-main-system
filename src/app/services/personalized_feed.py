from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.app.services.feed_cursor import (
    InvalidFeedCursorError, decode_feed_cursor, encode_feed_cursor, feed_scope,
)
from src.entities.dto.feed import FeedPosition, InfiniteFeedResponse
from src.entities.repositories.personalized_feed import (
    FeedCandidates, HomeFeedSnapshot, PersonalizedFeedRepository,
)


WINDOW_SIZE = 200
CURSOR_PREFIX = "personal."
CARD_ORDER = (
    "interests", "following", "interests", "recent", "interests",
    "interests", "interests", "following", "interests", "recent",
    "interests", "following", "interests", "interests", "interests",
    "recent", "interests", "following", "interests", "interests",
)
FOLLOWING_SLOTS = CARD_ORDER.count("following")
PERSONALIZED_SLOTS = len(CARD_ORDER) - CARD_ORDER.count("recent")


class FeedSessionExpiredError(InvalidFeedCursorError):
    pass


def diverse_window(candidates: FeedCandidates) -> list[UUID]:
    """Preserve source slots. Relax soft limits instead of dropping eligible works."""
    info = candidates.details
    ordered: list[UUID] = []
    used: set[UUID] = set()
    recent = candidates.recent
    # Discovery rotates through newest, less exposed artists and adjacent interests.
    order = {work: index for index, work in enumerate(candidates.interests)}
    sources = {
        "following": candidates.following, "interests": candidates.interests, "recent": recent,
    }
    while len(ordered) < WINDOW_SIZE:
        # Reserve following before interests so overlap cannot consume its slots.
        reserved: dict[str, list[UUID]] = {}
        for key, count in (("following", FOLLOWING_SLOTS), ("interests", PERSONALIZED_SLOTS)):
            group: list[UUID] = []
            reserved[key] = group
            if key == "interests":
                count -= len(reserved["following"])
            artists: dict[UUID, int] = {}
            topics: dict[str, int] = {}
            pending = [w for w in sources[key] if w not in used]
            for _ in range(min(count, len(pending))):
                def cost(pair: tuple[int, UUID]) -> tuple[int, int, int]:
                    rank, work = pair
                    item = info[work]
                    repeats = artists.get(item.artist, 0)
                    theme = topics.get(item.topic, 0) if item.topic and key == "interests" else 0
                    return item.prior, int(item.discouraged), rank + repeats * 3 + theme * 2

                _, pick = min(enumerate(pending), key=cost)
                pending.remove(pick)
                group.append(pick)
                used.add(pick)
                item = info[pick]
                artists[item.artist] = artists.get(item.artist, 0) + 1
                if item.topic:
                    topics[item.topic] = topics.get(item.topic, 0) + 1
        page_start = len(ordered)
        discovery = 0
        for key in CARD_ORDER:
            if key == "following" and not reserved[key]:
                key = "interests"
            pool = reserved.get(key) or []
            if not pool:
                pool = [w for w in recent if w not in used]
                if not pool:
                    continue
                key = "recent"
            position = len(ordered) - page_start
            previous = info[ordered[-1]].artist if ordered else None
            early = [info[w].artist for w in ordered[page_start:]] if position < 6 else []

            def priority(pair: tuple[int, UUID]) -> tuple[int, ...]:
                index, work = pair
                card = info[work]
                variety = 2 * int(early.count(card.artist) >= 2) + int(card.artist == previous)
                choice = 0
                if key == "recent":
                    if discovery == 1:
                        choice = card.shown + 2 * sum(info[w].artist == card.artist for w in ordered)
                    elif discovery == 2:
                        choice = order.get(work, WINDOW_SIZE + 1)
                return card.prior, int(card.discouraged), variety, choice, index

            index, work = min(enumerate(pool), key=priority)
            if key == "recent":
                used.add(work)
                discovery += 1
            else:
                pool.pop(index)
            ordered.append(work)
        if len(ordered) == page_start:
            break
    return ordered


def mix_candidates(candidates: FeedCandidates) -> list[UUID]:
    if candidates.details:
        return diverse_window(candidates)
    streams = {
        "following": iter(candidates.following), "interests": iter(candidates.interests),
        "recent": iter(candidates.recent),
    }
    used: set[UUID] = set()

    def take(source: str, count: int) -> list[UUID]:
        stream = streams[source]
        chosen: list[UUID] = []
        while len(chosen) < count and (work_id := next(stream, None)) is not None:
            if work_id not in used:
                chosen.append(work_id)
                used.add(work_id)
        return chosen

    ordered: list[UUID] = []
    while len(ordered) < WINDOW_SIZE:
        followed = take("following", FOLLOWING_SLOTS)
        matched = take("interests", PERSONALIZED_SLOTS - len(followed))
        discovered = take("recent", len(CARD_ORDER) - len(followed) - len(matched))
        if not (followed or matched or discovered):
            break
        # Reserve groups first. Use surplus interest cards for unfilled following
        # slots and use discovery for other empty positions.
        groups = {
            "following": iter(followed), "interests": iter(matched), "recent": iter(discovered),
        }
        for slot in CARD_ORDER:
            card = next(groups[slot], None)
            if card is None and slot == "following":
                card = next(groups["interests"], None)
            if card is None and slot != "recent":
                card = next(groups["recent"], None)
            if card is not None:
                ordered.append(card)
    return ordered[:WINDOW_SIZE]


class PersonalizedHomeFeed:
    def __init__(self, repository: PersonalizedFeedRepository) -> None:
        self._repository = repository

    async def page(
        self, viewer_id: UUID, type_code: str | None, limit: int, cursor: str | None,
    ) -> InfiniteFeedResponse | None:
        scope = feed_scope(type_code, None)
        offset = 0
        before = None
        if cursor is None:
            as_of = datetime.now(UTC)
            candidates = await self._repository.candidates(viewer_id, type_code, as_of, WINDOW_SIZE)
            if not (candidates.interests or candidates.following or any(i.prior for i in candidates.details.values())):
                return None
            snapshot = HomeFeedSnapshot(uuid4(), as_of, mix_candidates(candidates))
            await self._repository.save_snapshot(viewer_id, type_code, snapshot)
        else:
            parts = cursor.split(".")
            try:
                if len(cursor) > 650 or len(parts) not in (3, 4) or not parts[2].isdigit():
                    raise ValueError
                snapshot_id = UUID(parts[1])
                offset = int(parts[2])
                if offset > WINDOW_SIZE:
                    raise ValueError
                if len(parts) == 4:
                    before = decode_feed_cursor(parts[3], scope)
            except ValueError as error:
                raise InvalidFeedCursorError("Invalid or incompatible feed cursor.") from error
            saved = await self._repository.get_snapshot(viewer_id, type_code, snapshot_id)
            if saved is None:
                raise FeedSessionExpiredError("Feed session expired.")
            snapshot = saved
            if offset > len(snapshot.work_ids) or (before is not None and offset != len(snapshot.work_ids)):
                raise InvalidFeedCursorError("Invalid or incompatible feed cursor.")

        remaining = snapshot.work_ids[offset:]
        ranked = await self._repository.cards(viewer_id, type_code, remaining, limit + 1) if remaining else []
        prefix = f"{CURSOR_PREFIX}{snapshot.snapshot_id}."
        if len(ranked) > limit:
            next_offset = offset + remaining.index(ranked[limit - 1].work_id) + 1
            return InfiniteFeedResponse(
                items=ranked[:limit], next_cursor=f"{prefix}{next_offset}", has_next_page=True,
            )

        free = limit - len(ranked)
        tail = await self._repository.tail(viewer_id, type_code, snapshot, before, free + 1)
        has_next = len(tail) > free
        next_cursor = None
        if has_next:
            next_cursor = f"{prefix}{len(snapshot.work_ids)}"
            if free:
                last = tail[free - 1]
                next_cursor += "." + encode_feed_cursor(FeedPosition(last.created_at, last.work_id), scope)
        return InfiniteFeedResponse(
            items=ranked + tail[:free], next_cursor=next_cursor, has_next_page=has_next,
        )
