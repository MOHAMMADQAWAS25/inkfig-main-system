import json
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.web_checks import WebJob
from src.entities.dto.exhibitions import WebCheck


class SqlWebStore:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def claim(self, work_id: UUID | None) -> WebJob | None:
        # Commit the lease before reading private media or waiting for Google.
        async with self.session.begin():
            if work_id is None:
                await self.session.execute(text("""
                    update inkfig_internal.exhibition_web_checks j set status='unavailable'
                    where status in ('pending','retrying') and due_at <= now()
                      and (attempts >= 3 or not exists (
                          select 1 from public.exhibition_submissions s
                          where s.work_id=j.work_id and s.status='pending'))
                """))
            row = (await self.session.execute(text("""
                with candidate as (
                    select j.work_id, w.storage_path
                    from inkfig_internal.exhibition_web_checks j
                    join public.works w on w.work_id=j.work_id
                    join public.exhibition_submissions s on s.work_id=w.work_id
                        and s.exhibition_id=w.upload_exhibition_id
                    where s.status='pending' and w.status='published'
                      and w.storage_bucket='works-review' and w.mime_type like 'image/%'
                      and not exists (select 1 from inkfig_internal.exhibition_media_deletions d
                                      where d.work_id=w.work_id)
                      and (cast(:id as uuid) is null or j.work_id=:id)
                      and j.status in ('pending','retrying') and j.due_at<=now() and j.attempts<3
                    order by j.due_at limit 1 for update of j skip locked
                )
                update inkfig_internal.exhibition_web_checks j
                set attempts=j.attempts+1, due_at=now()+interval '2 minutes'
                from candidate c where c.work_id=j.work_id
                returning j.work_id,c.storage_path,j.attempts
            """), {"id": work_id})).first()
        return WebJob(*row) if row else None

    async def finish(self, job: WebJob, result: WebCheck) -> None:
        async with self.session.begin():
            await self.session.execute(text("""
                update inkfig_internal.exhibition_web_checks j
                set status=:status, sources=cast(:sources as jsonb), due_at=now()+interval '10 minutes'
                where work_id=:id and attempts=:attempt and status in ('pending','retrying')
                  and exists (select 1 from public.exhibition_submissions s
                              where s.work_id=j.work_id and s.status='pending')
            """), {"id": job.work_id, "attempt": job.attempt, "status": result.status,
                   "sources": json.dumps([source.model_dump() for source in result.sources])})
