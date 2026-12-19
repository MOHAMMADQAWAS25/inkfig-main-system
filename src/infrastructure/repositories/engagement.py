from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.engagement import ViewSignal
from src.infrastructure.db.postgres.session import get_session_factory


ELIGIBLE = """
    from inkfig_internal.visible_works w
    join public.user_accounts a on a.user_id=w.owner_user_id and a.account_status='active'
    where w.status='published' and coalesce(w.published_at,w.created_at)<=now()
        and w.owner_user_id<>:viewer
"""


class SqlEngagementStore:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def eligible_media(self, viewer: UUID, ids: list[UUID]) -> dict[UUID, tuple[bool, int | None]]:
        rows = await self.db.execute(text("""
            select w.work_id, w.mime_type like 'video/%' as video, w.video_duration_ms
        """ + ELIGIBLE + " and w.work_id=any(cast(:ids as uuid[]))"), {"viewer": viewer, "ids": ids})
        return {row.work_id: (row.video, row.video_duration_ms) for row in rows}

    async def record(self, viewer: UUID, signals: list[ViewSignal]) -> None:
        # Ordered conflict locks, one write per batch. Replays never add points.
        await self.db.execute(text("""
            insert into inkfig_internal.work_engagements as old
                (user_id,work_id,last_seen_at,best_ms,score,scored_at)
            select :viewer,id,now(),ms,points,case when points>0 then now() end
            from unnest(cast(:ids as uuid[]), cast(:times as integer[]), cast(:points as real[]))
                as samples(id,ms,points)
            order by id
            on conflict(user_id,work_id) do update set
                last_seen_at=now(),
                best_ms=case when excluded.score>old.score or old.scored_at<=now()-interval '30 days'
                    then excluded.best_ms else old.best_ms end,
                score=case when excluded.score>old.score or old.scored_at<=now()-interval '30 days'
                    then excluded.score else old.score end,
                scored_at=case when excluded.score>old.score or old.scored_at<=now()-interval '30 days'
                    then excluded.scored_at else old.scored_at end
            where old.hidden_at is null and (old.last_seen_at<now()-interval '1 hour'
                or excluded.score>old.score or old.scored_at<=now()-interval '30 days')
        """), {"viewer": viewer, "ids": [s.work_id for s in signals],
               "times": [s.milliseconds for s in signals], "points": [s.score for s in signals]})
        await self.db.commit()

    async def feedback(self, viewer: UUID, work: UUID, hidden: bool) -> bool:
        args = {"viewer": viewer, "work": work}
        if hidden:
            result = await self.db.scalar(text("""
                insert into inkfig_internal.work_engagements(user_id,work_id,hidden_at)
                select :viewer,w.work_id,now()
            """ + ELIGIBLE + """
                and w.work_id=:work
                on conflict(user_id,work_id) do update set hidden_at=now()
                returning work_id
            """), args)
        else:
            await self.db.execute(text("""
                update inkfig_internal.work_engagements set hidden_at=null
                where user_id=:viewer and work_id=:work and hidden_at is not null and last_seen_at is not null
            """), args)
            await self.db.execute(text("""
                delete from inkfig_internal.work_engagements
                where user_id=:viewer and work_id=:work and last_seen_at is null
            """), args)
            result = work
        await self.db.commit()
        return result is not None


async def expire_engagements() -> None:
    async with get_session_factory()() as db:
        await db.execute(text("""
            delete from inkfig_internal.work_engagements where ctid in (
                select ctid from inkfig_internal.work_engagements
                where hidden_at is null and last_seen_at<=now()-interval '30 days'
                order by last_seen_at limit 5000 for update skip locked)
        """))
        await db.execute(text("""
            update inkfig_internal.work_engagements set best_ms=0,score=0,scored_at=null
            where ctid in (select ctid from inkfig_internal.work_engagements
                where scored_at<=now()-interval '30 days'
                order by scored_at limit 5000 for update skip locked)
        """))
        await db.execute(text("""
            update inkfig_internal.work_engagements set last_seen_at=null
            where hidden_at is not null and last_seen_at<=now()-interval '30 days'
        """))
        await db.commit()
