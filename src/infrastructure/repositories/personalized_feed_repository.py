from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.feed import FeedCardResponse, FeedPosition
from src.entities.repositories.personalized_feed import CandidateInfo, FeedCandidates, HomeFeedSnapshot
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
            ), activity as materialized (
                select g.* from inkfig_internal.work_engagements g join viewer v using(user_id)
                where hidden_at is not null or last_seen_at > cast(:as_of as timestamptz) - interval '30 days'
            ), interactions as (
                select work_id, 1 as points, created_at from public.work_likes join viewer using(user_id)
                union all
                select work_id, 3 as points, created_at from public.work_saves join viewer using(user_id)
            ), explicit_points as (
                select work_id, sum(points * (0.2 + 0.8 * power(0.5::float,
                    greatest(0,extract(epoch from (cast(:as_of as timestamptz)-created_at)))/2592000.0
                ))) as points from interactions group by work_id
            ), valid_signals as (
                select w.work_id, w.owner_user_id, coalesce(i.points,0) as direct,
                    case when g.scored_at > cast(:as_of as timestamptz) - interval '30 days' then g.score * power(0.5::float,
                        greatest(0,extract(epoch from (cast(:as_of as timestamptz)-g.scored_at)))/604800.0)
                    else 0 end as passive
                from explicit_points i full join activity g using(work_id)
                join inkfig_internal.visible_works w on w.work_id=coalesce(i.work_id,g.work_id)
                join public.user_accounts a on a.user_id=w.owner_user_id and a.account_status='active'
                where w.owner_user_id != :viewer and w.status='published'
                    and coalesce(w.published_at,w.created_at)<=:as_of and g.hidden_at is null
                    and (i.points>0 or g.score>0)
            ), signals as materialized (
                -- P <= E/4 means P / (E+P) <= 20%. With no explicit feedback, bootstrap from views.
                select work_id,owner_user_id,direct, direct + passive * case when sum(direct) over ()>0
                    then least(1.0, sum(direct) over () / nullif(4 * sum(passive) over (),0))
                    else 1 end as points from valid_signals where direct+passive>0
            ), preferences as (
                select wt.tag_key, sum(i.points * {TAG_SHARE}) as points
                from signals i join public.work_tags wt using(work_id)
                group by wt.tag_key
            ), negative_tags as (
                select wt.tag_key from activity g join public.work_tags wt using(work_id)
                join inkfig_internal.visible_works w using(work_id)
                where g.hidden_at > cast(:as_of as timestamptz) - interval '30 days'
                group by wt.tag_key having count(distinct g.work_id)>=2
            ), affinity as (
                select owner_user_id, sum(points) as points from signals group by owner_user_id
            ), eligible as materialized (
                select w.work_id, w.owner_user_id, w.created_at, coalesce(w.published_at,w.created_at) published,
                    case when i.work_id is not null then 2
                         when g.last_seen_at > cast(:as_of as timestamptz) - interval '72 hours' then 1 else 0 end as prior
                from inkfig_internal.visible_works w
                join public.user_accounts a on a.user_id = w.owner_user_id
                join public.work_types t on t.type_id = w.type_id
                left join activity g on g.work_id=w.work_id
                left join explicit_points i on i.work_id=w.work_id
                where w.status='published' and a.account_status='active' and g.hidden_at is null
                    and coalesce(w.published_at,w.created_at)<=:as_of {category_filter}
            ), seeds as (
                select s.work_id,s.points,coalesce(t.tag_key,s.work_id::text) as topic,
                    row_number() over(partition by coalesce(t.tag_key,s.work_id::text)
                        order by s.points desc,s.work_id) as depth
                from signals s left join public.work_tags t on t.work_id=s.work_id and t.position=0
                join public.work_embeddings e on e.work_id=s.work_id
            ), anchors as (
                select seeds.*,e.embedding,e.model_name
                from (select * from seeds order by depth,points desc,work_id limit 12) seeds
                join public.work_embeddings e using(work_id)
            ), neighbours as (
                -- Keep each interest separate. The index probe is bounded even on large catalogues.
                select n.work_id, a.topic, n.sim * sqrt(a.points / greatest(1.0,
                    (select max(points) from anchors))) as strength
                from anchors a cross join lateral (
                    select e.work_id,1-(e.embedding operator(extensions.<=>) a.embedding) as sim
                    from public.work_embeddings e
                    where e.model_name=a.model_name and e.work_id!=a.work_id
                    order by e.embedding operator(extensions.<=>) a.embedding limit 40
                ) n where n.sim>=0.30
            ), visual as (
                select distinct on (work_id) work_id,topic,strength
                from neighbours order by work_id,strength desc,topic
            ), tags as (
                select wt.work_id,sum(p.points * {TAG_SHARE}) as points,
                    (array_agg(wt.tag_key order by p.points * {TAG_SHARE} desc,wt.tag_key))[1] as topic
                from preferences p join public.work_tags wt using(tag_key)
                join eligible w using(work_id)
                group by wt.work_id
            ), discouraged as (
                select distinct work_id from public.work_tags join negative_tags using(tag_key)
            ), interest_scores as (
                select w.work_id,w.created_at,w.prior,coalesce(t.topic,v.topic) as topic,
                    (case when v.work_id is null then 0.85 * t.points / (select max(points) from preferences)
                          when not exists(select 1 from public.work_tags x where x.work_id=w.work_id)
                              or not exists(select 1 from preferences) then 0.85 * v.strength
                          else 0.45 * coalesce(t.points,0) / (select max(points) from preferences)
                             + 0.40 * v.strength end
                     + 0.10 * power(0.5::float,extract(epoch from (cast(:as_of as timestamptz)-w.published))/1209600.0)
                     + 0.05 * coalesce(f.points / (select max(points) from affinity),0)
                    ) * case when d.work_id is null then 1.0 else 0.6 end as score
                from eligible w left join tags t using(work_id) left join visual v using(work_id)
                left join affinity f using(owner_user_id) left join discouraged d using(work_id)
                where w.owner_user_id <> :viewer and (t.work_id is not null or v.work_id is not null)
            ), pools as (
                select array(
                    select w.work_id from eligible w
                    join public.user_follows f on f.followed_user_id=w.owner_user_id
                    join viewer v on v.user_id=f.follower_user_id
                    where w.owner_user_id <> :viewer
                    order by w.prior,w.created_at desc,w.work_id desc limit :size
                ) as following, array(
                    select work_id from interest_scores
                    order by prior,score desc,created_at desc,work_id desc limit :size
                ) as interests, array(
                    select work_id from eligible order by created_at desc,work_id desc limit :size
                ) as recent
            )
            select pools.*,(
                select json_agg(json_build_array(w.work_id,w.owner_user_id,w.prior,s.topic,
                    coalesce(a.shown,0),d.work_id is not null))
                from eligible w
                left join interest_scores s using(work_id)
                left join discouraged d using(work_id)
                left join (
                    select e.owner_user_id,count(*) as shown from eligible e join activity g using(work_id)
                    where g.last_seen_at is not null group by e.owner_user_id
                ) a using(owner_user_id)
                where w.work_id=any(pools.following || pools.interests || pools.recent)
            ) as details from pools
        """), parameters)).one()
        details = {
            UUID(work): CandidateInfo(UUID(artist), prior, topic, shown, discouraged)
            for work, artist, prior, topic, shown, discouraged in (row.details or [])
        }
        return FeedCandidates(row.following, row.interests, row.recent, details)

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
