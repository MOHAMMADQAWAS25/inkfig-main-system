from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.feed import FeedCardResponse, FeedPosition
from src.entities.repositories.personalized_feed import FeedCandidates, HomeFeedSnapshot
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository, work_category_filter


# Only assignments written during a staggered deployment can lack persisted shares.
TAG_SHARE = """coalesce(wt.tag_share, 1.0 / (
    select count(*) from public.work_tags sibling where sibling.work_id = wt.work_id
))"""


class SqlAlchemyPersonalizedFeedRepository:
    def __init__(self, session: AsyncSession, works: SqlAlchemyWorkRepository) -> None:
        self._session, self._works = session, works

    async def candidates(
        self, viewer_id: UUID, type_code: str | None, as_of: datetime, size: int
    ) -> FeedCandidates:
        parameters: dict[str, object] = {"viewer": viewer_id, "as_of": as_of, "size": size}
        category_filter = f"and {work_category_filter(type_code, parameters)}" if type_code is not None else ""
        row = (await self._session.execute(text(f"""
            with viewer as (
                select user_id from public.user_accounts
                where user_id = :viewer and account_status = 'active'
            ), interactions as (
                select l.work_id, 1 as points from public.work_likes l join viewer v using (user_id)
                union all
                select s.work_id, 3 as points from public.work_saves s join viewer v using (user_id)
            ), interacted_works as (
                select work_id, sum(points) as points from interactions group by work_id
            ), preferences as (
                select wt.tag_key, sum(i.points * {TAG_SHARE}) as points
                from interacted_works i
                join inkfig_internal.visible_works w on w.work_id = i.work_id and w.status = 'published'
                join public.user_accounts a on a.user_id = w.owner_user_id and a.account_status = 'active'
                join public.work_tags wt on wt.work_id = i.work_id
                group by wt.tag_key
            ), matching_ids as (
                select distinct wt.work_id from preferences p
                join public.work_tags wt on wt.tag_key = p.tag_key
            ), eligible as not materialized (
                select w.work_id, w.owner_user_id, w.created_at
                from inkfig_internal.visible_works w
                join public.user_accounts a on a.user_id = w.owner_user_id
                join public.work_types t on t.type_id = w.type_id
                where w.status = 'published' and a.account_status = 'active'
                    and coalesce(w.published_at, w.created_at) <= :as_of {category_filter}
            ), interest_scores as (
                select w.work_id, w.created_at, sum(coalesce(p.points, 0) * {TAG_SHARE}) as score
                from matching_ids m join eligible w on w.work_id = m.work_id
                join public.work_tags wt on wt.work_id = w.work_id
                left join preferences p on p.tag_key = wt.tag_key
                where w.owner_user_id <> :viewer
                group by w.work_id, w.created_at
            )
            select array(
                select w.work_id from eligible w
                join public.user_follows f on f.followed_user_id = w.owner_user_id
                join viewer v on v.user_id = f.follower_user_id
                where w.owner_user_id <> :viewer
                order by w.created_at desc, w.work_id desc limit :size
            ) as following, array(
                select work_id from interest_scores
                order by score desc, created_at desc, work_id desc limit :size
            ) as interests, array(
                select work_id from eligible order by created_at desc, work_id desc limit :size
            ) as recent
        """), parameters)).one()
        return FeedCandidates(row.following, row.interests, row.recent)

    async def save_snapshot(
        self, viewer_id: UUID, type_code: str | None, snapshot: HomeFeedSnapshot
    ) -> None:
        await self._session.execute(text("""
            delete from public.home_feed_snapshots where snapshot_id in (
                select snapshot_id from public.home_feed_snapshots
                where expires_at <= now() order by expires_at limit 100 for update skip locked
            )
        """))
        await self._session.execute(text("""
            insert into public.home_feed_snapshots
                (snapshot_id, viewer_id, type_code, as_of, expires_at, work_ids)
            values (:id, :viewer, :category, :as_of, now() + interval '30 minutes',
                    cast(:works as uuid[]))
        """), {
            "id": snapshot.snapshot_id, "viewer": viewer_id, "category": type_code,
            "as_of": snapshot.as_of, "works": snapshot.work_ids,
        })
        await self._session.commit()

    async def get_snapshot(
        self, viewer_id: UUID, type_code: str | None, snapshot_id: UUID
    ) -> HomeFeedSnapshot | None:
        row = (await self._session.execute(text("""
            select s.as_of, s.work_ids from public.home_feed_snapshots s
            join public.user_accounts a on a.user_id = s.viewer_id and a.account_status = 'active'
            where s.snapshot_id = :id and s.viewer_id = :viewer
                and s.type_code is not distinct from cast(:category as text)
                and s.expires_at > now()
        """), {"id": snapshot_id, "viewer": viewer_id, "category": type_code})).one_or_none()
        return HomeFeedSnapshot(snapshot_id, row.as_of, row.work_ids) if row else None

    async def cards(
        self, viewer_id: UUID, type_code: str | None, work_ids: list[UUID], limit: int
    ) -> list[FeedCardResponse]:
        return await self._works.list_feed_cards(
            viewer_id, limit, None, type_code, None, ordered_ids=work_ids,
        )

    async def tail(
        self, viewer_id: UUID, type_code: str | None, snapshot: HomeFeedSnapshot,
        before: FeedPosition | None, limit: int,
    ) -> list[FeedCardResponse]:
        return await self._works.list_feed_cards(
            viewer_id, limit, before, type_code, None, as_of=snapshot.as_of, exclude_ids=snapshot.work_ids,
        )
