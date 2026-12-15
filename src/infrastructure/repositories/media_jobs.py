from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.media_jobs import MediaJob

_FIELDS = """
 j.work_id, j.job_id, j.kind, j.state, w.owner_user_id as owner, j.error_status, j.error_detail, j.attempts
"""
_TABLE = "inkfig_internal.media_jobs"


class SqlJobStore:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def schedule(self, work: UUID, owner: UUID) -> MediaJob | None:
        async with self.db.begin():
            # Serialize two tabs submitting the same upload. A retry replaces
            # the generation ID so a late delivery cannot finish a newer job.
            row = (await self.db.execute(text("""
                select status, mime_type from public.works
                 where work_id=:work and owner_user_id=:owner
                   and status in ('draft','published') for update
            """), dict(work=work, owner=owner))).first()
            if not row:
                return None
            kind = "video" if row.mime_type.startswith("video/") else "image"
            job_id = uuid4()
            if row.status == "published":
                return MediaJob(work, job_id, kind, "published", owner)
            if await self.db.scalar(text("""
                select exists(select 1 from public.work_content_reviews
                 where work_id=:work and scope='public' and status='pending')
            """), dict(work=work)):
                return MediaJob(work, job_id, kind, "pending_review", owner)
            created = await self.db.scalar(text(f"""
                insert into {_TABLE} as j(work_id,job_id,kind,state)
                values(:work,:job,:kind,'queued')
                on conflict(work_id) do update set job_id=excluded.job_id, state='queued',
                  changed_at=clock_timestamp(), attempts=0, error_status=null, error_detail=null
                where j.state='failed' returning job_id
            """), dict(work=work, job=job_id, kind=kind))
            if created:
                return MediaJob(work, job_id, kind, "queued", owner, should_dispatch=True)
            return await self._get(work, owner)

    async def _get(self, work: UUID, owner: UUID) -> MediaJob | None:
        row = (await self.db.execute(text(f"""
            select {_FIELDS} from {_TABLE} j join public.works w using(work_id)
             where w.work_id=:work and w.owner_user_id=:owner
        """), dict(work=work, owner=owner))).mappings().first()
        return MediaJob(**row) if row else None

    async def status(self, work: UUID, owner: UUID) -> MediaJob | None:
        async with self.db.begin():
            return await self._get(work, owner)

    async def claim(self, job: UUID, kind: str) -> MediaJob | None:
        async with self.db.begin():
            row = (await self.db.execute(text(f"""
                update {_TABLE} j set state='processing', attempts=j.attempts+1, changed_at=clock_timestamp()
                from public.works w where j.work_id=w.work_id and j.job_id=:job and j.kind=:kind
                  and (j.state='queued' or (j.state='processing'
                       and j.changed_at < clock_timestamp()-interval '3 minutes'))
                returning {_FIELDS}
            """), dict(job=job, kind=kind))).mappings().first()
            if row is None:
                return None
            if not await self.db.scalar(text("""
                select exists(select 1 from public.user_accounts a join public.user_roles r using(user_id)
                    join public.role_permissions p using(role_code)
                    where a.user_id=:owner and a.is_active and a.account_status='active'
                      and a.email_verified_at is not null and p.permission_code='works.upload')
            """), dict(owner=row['owner'])):
                await self.db.execute(text(f"""
                    update {_TABLE} set state='failed',error_status=403,
                       error_detail='Upload permission is required.' where job_id=:job
                """), dict(job=job))
                return None
            return MediaJob(**row)

    async def finish(self, job: UUID, state: str, status: int | None = None,
                     detail: str | None = None) -> None:
        # Release any aborted transaction left by the processor before writing status.
        await self.db.rollback()
        async with self.db.begin():
            await self.db.execute(text(f"""
                update {_TABLE} set state=:state, error_status=:status, error_detail=:detail,
                    changed_at=clock_timestamp() where job_id=:job and state='processing'
            """), dict(job=job, state=state, status=status, detail=detail))

    async def recover(self) -> list[MediaJob]:
        async with self.db.begin():
            await self.db.execute(text(f"""
                update {_TABLE} set state='failed',error_status=503,
                    error_detail='Media processing timed out. Please retry.'
                where state='processing' and attempts>=5
                    and changed_at < clock_timestamp()-interval '3 minutes'
            """))
            rows = (await self.db.execute(text(f"""
                select {_FIELDS} from {_TABLE} j join public.works w using(work_id)
                where j.state in ('queued','processing')
                  and j.changed_at < clock_timestamp()-interval '12 minutes'
                order by j.changed_at limit 20
            """))).mappings()
            return [MediaJob(**row) for row in rows]
