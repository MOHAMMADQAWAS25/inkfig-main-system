from src.infrastructure.repositories.exhibition_media import delivery_media, exhibition_media_sql, private_submission_media
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.repositories.exhibition_rating_sql import rating_state_sql

from src.entities.dto.media import ImageSize
from src.entities.dto.works import UpdateWorkRequest
from src.entities.dto.exhibitions import SubmissionAttempt
from src.infrastructure.repositories import rejected_media, resubmissions, media_erasure
from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.entities.dto.exhibitions import (
    Exhibition,
    ExhibitionError,
    ExhibitionInput,
    Submission,
)
from src.entities.exceptions.works import StorageDeleteError
from src.infrastructure.integrations.notification_realtime import (
    publish_exhibition_updates,
)
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.integrations.watermark_queue import notify_media_change


_WEB_MATCH = """
    (select jsonb_build_object('status',wc.status,'sources',wc.sources)
     from inkfig_internal.exhibition_web_checks wc
     where wc.work_id=s.work_id and s.status='pending'
       and w.upload_exhibition_id=s.exhibition_id and w.mime_type like 'image/%') as web_check,
"""

# Project this scalar only on the manager page. The submission order, not the
# current filter or page, determines which work came first.
_DUPLICATE_MATCH = """
    (
        select jsonb_build_object(
            'exhibition_id', best.exhibition_id, 'exhibition_name', best.name,
            'submission_id', best.submission_id, 'work_id', best.work_id,
            'similarity', least(1.0, best.similarity)
        )
        from (
            select prev.exhibition_id, event.name, prev.submission_id, prev.work_id,
                   nullif(1 - (src.embedding operator(extensions.<=>) other.embedding),
                          'NaN'::float8) as similarity
            from public.work_embeddings src
            join public.work_embeddings other on other.model_name = src.model_name
                and other.work_id <> src.work_id
            join public.exhibition_submissions prev on prev.work_id = other.work_id
                and prev.status = 'approved'
            join public.exhibitions event on event.exhibition_id = prev.exhibition_id
            join public.works artwork on artwork.work_id = prev.work_id
                and artwork.status = 'published'
            join public.user_accounts artist on artist.user_id = artwork.owner_user_id
                and artist.account_status = 'active'
            where src.work_id = s.work_id
              and (prev.created_at, prev.submission_id) < (s.created_at, s.submission_id)
              and (prev.exhibition_id = s.exhibition_id or
                   coalesce(event.event_ends_at, event.event_at + interval '24 hours') <= now())
            order by similarity desc nulls last, prev.created_at, prev.submission_id
            limit 1
        ) best
        where best.similarity >= 0.80
    ) as possible_duplicate,
"""


# Use the authoritative primary address, never a session claim or backup email.
# Existing accounts follow the same rule as new signups without a data backfill.
_STUDENT_SQL = "lower(btrim(email)) ~ '^[0-9]{8}@students[.]hebron[.]edu$'"


class SqlAlchemyExhibitionRepository:
    async def leaderboard(self, exhibition_id: UUID, limit: int, cursor: int, type_id: UUID | None = None) -> dict[str, Any]:
        from src.infrastructure.repositories.exhibition_leaderboard_sql import leaderboard_sql

        await self._finalize_closed()
        rows = (await self.session.execute(text(leaderboard_sql()), {
            "id": exhibition_id, "limit": limit, "cursor": cursor, "type_id": type_id,
        })).mappings().all()
        if not rows:
            raise ExhibitionError(404, "Exhibition not found.")
        items = []
        for row in rows:
            if row["work_id"] is None:
                continue
            if not row["storage_path"]:
                # Do not mint a URL or return the real work ID for a hidden position.
                items.append({key: row[key] for key in ("rank", "average", "vote_count", "leaderboard_score")} | {
                    "unavailable": True, "work_id": UUID(int=0), "title": "", "artist_name": "",
                    "image_url": "", "artist_avatar_url": None, "type_name_en": "", "type_name_ar": "",
                })
                continue
            media = delivery_media(self.works, row["storage_path"], row.get("watermark_prefix"), row.get("media"))
            items.append({key: row[key] for key in (
                "rank", "work_id", "average", "vote_count", "leaderboard_score", "title", "artist_name",
                "type_name_en", "type_name_ar",
            )} | {
                "image_url": media["image_url"],
                "preview_sizes": (media.get("media") or {}).get("sizes"),
                "video_url": media["video_url"],
                "video_duration_ms": row.get("video_duration_ms") if media["video_url"] else None,
                "artist_avatar_url": self.works.profile_avatar_url(row["avatar_object_path"]),
            })
        first = rows[0]
        return {"items": items, "total": first["total"],
                "fetched_at": first["fetched_at"], "started": first["started"],
                "voting_open": first["voting_open"],
                "next_cursor": cursor + limit if cursor + limit < first["total"] else None}

    def __init__(
        self,
        session: AsyncSession,
        banners: SupabaseWorkStorage,
        works: SupabaseWorkStorage,
        *, banner_variants: bool = False, web_detection: bool = False,
    ) -> None:
        self.session, self.banners, self.works = session, banners, works
        self.banner_variants = banner_variants
        self.web_detection = web_detection

    async def _finalize_closed(self) -> None:
        if await self.session.scalar(text("""
            select exists(select 1 from exhibitions e where coalesce(e.event_ends_at,e.event_at+interval '24 hours')<=statement_timestamp()
              and not exists(select 1 from inkfig_internal.final_boards f where f.exhibition_id=e.exhibition_id))
        """)):
            await self.session.execute(text("select inkfig_internal.freeze_boards()"))
            await self.session.commit()

    async def pending_counts(self) -> dict[str, Any]:
        await self._finalize_closed()
        rows = (await self.session.execute(text("""
            select s.exhibition_id,
                   count(*) filter(where s.status='pending') submissions,
                   count(*) filter(where s.withdrawal_status='pending') withdrawals
            from exhibition_submissions s join works w on w.work_id=s.work_id
            join user_accounts a on a.user_id=s.user_id
            where a.account_status='active' and w.status='published'
              and (s.status='pending' or s.withdrawal_status='pending')
              and not exists(select 1 from full_exhibition_blocks b where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)
              and not exists(select 1 from exhibition_submission_history h where h.submission_id=s.submission_id and h.action='expired')
            group by s.exhibition_id
        """))).mappings().all()
        items = [dict(row) for row in rows]
        return {"items": items, "total": sum(int(row["submissions"]) + int(row["withdrawals"]) for row in rows)}

    async def decision_notification(self, exhibition_id: UUID, submission_id: UUID, actor: UUID, event: str, reason: str | None, key: str) -> None:
        await self.session.execute(text("""
            insert into notifications(recipient_user_id,actor_user_id,event_type,work_id,
                exhibition_id,submission_id,exhibition_name,decision_reason,decision_key)
            select s.user_id,:actor,:event,s.work_id,s.exhibition_id,s.submission_id,e.name,:reason,:key
            from exhibition_submissions s join exhibitions e on e.exhibition_id=s.exhibition_id
            where s.exhibition_id=:id and s.submission_id=:submission and s.user_id<>:actor
            on conflict do nothing
        """), {"id": exhibition_id, "submission": submission_id, "actor": actor, "event": event, "reason": reason, "key": key})

    async def allowed(self, user_id: UUID, permission: str) -> bool:
        return bool(
            await self.session.scalar(
                text("""
            select exists(select 1 from user_accounts a join user_roles r on r.user_id=a.user_id
            join role_permissions p on p.role_code=r.role_code
            where a.user_id=:user and a.account_status='active' and a.is_active=true
            and a.email_verified_at is not null and p.permission_code=:permission)
        """),
                {"user": user_id, "permission": permission},
            )
        )

    def exhibition(self, row: RowMapping) -> Exhibition:
        data: dict[str, Any] = dict(row)
        path = data.pop("banner_path")
        widths = data.pop("banner_widths", None) or data.pop("r2_banner_widths", None)
        data.pop("r2_banner_widths", None)
        logo = data.pop("logo_path", None)
        now = datetime.now(UTC)
        return Exhibition(
            **data,
            logo_url=self.banners.public_url(logo) if logo else None,
            banner_url=self.banners.public_url(path) if path else None,
            banner_sizes=[ImageSize(w=w, url=self.banners.public_url(f"{path}.feed-{w}.webp"))
                          for w in sorted(widths)] if path and widths else None,
            participation_open=data["participation_opens_at"]
            <= now
            < data["participation_closes_at"],
        )

    async def is_administrator(self, user_id: UUID) -> bool:
        return bool(await self.session.scalar(text("""
            select exists(select 1 from user_roles
            where user_id=:user and role_code in ('admin','system_administrator'))
        """), {"user": user_id}))

    async def delete(self, exhibition_id: UUID, actor: UUID | None = None) -> None:
        # R2 jobs and the audit snapshot commit atomically with the exhibition delete.
        durable = isinstance(self.works, R2ImageStorage)
        renders: list[UUID] = []
        try:
            await self.lock(exhibition_id)
            path = await self.session.scalar(
                text("select banner_path from exhibitions where exhibition_id=:id"),
                {"id": exhibition_id},
            )
            logo_path = await self.session.scalar(
                text("select logo_path from exhibitions where exhibition_id=:id"),
                {"id": exhibition_id},
            )
            counts_changed = await self.session.scalar(text("""
                select exists (
                    select 1 from exhibition_submissions s
                    join works w on w.work_id=s.work_id
                    join user_accounts a on a.user_id=s.user_id
                    where s.exhibition_id=:id and w.status='published'
                      and a.account_status='active'
                      and (s.status='pending' or s.withdrawal_status='pending')
                )
            """), {"id": exhibition_id})
            if durable:
                await self.session.execute(text("select set_config('inkfig.deleting_actor',:actor,true)"),
                                           {"actor": str(actor) if actor else ""})
                renders = list((await self.session.execute(text("""
                    select submission_id from exhibition_submissions where exhibition_id=:id
                """), {"id": exhibition_id})).scalars())
            else:
                for asset in (path, logo_path):
                    if asset:
                        await self.banners.delete_object(str(asset))
            await self.session.execute(
                text("delete from exhibitions where exhibition_id=:id"),
                {"id": exhibition_id},
            )
            await self.session.commit()
        except (StorageDeleteError, httpx.HTTPError) as error:
            await self.session.rollback()
            raise ExhibitionError(503, "Exhibition banner cleanup failed. Please retry deletion.") from error
        except Exception:
            await self.session.rollback()
            raise
        if durable:
            await media_erasure.wake(self.session, self.works, renders)
        if counts_changed:
            await publish_exhibition_updates(self.session, exhibition_id)

    def _banner_columns(self) -> str:
        # Supabase stores banner derivatives without a media column. Read only
        # exact sibling keys, including nonstandard widths for small originals.
        if not self.banner_variants:
            return ""
        return """, array(
            select substring(o.name from '[.]feed-([1-9][0-9]{0,4})[.]webp$')::integer
            from storage.objects o
            where o.bucket_id = 'exhibition-banners'
              and o.name like exhibitions.banner_path || '.feed-%.webp'
              and starts_with(o.name, exhibitions.banner_path || '.feed-')
              and substr(o.name, length(exhibitions.banner_path)+1) ~ '^[.]feed-[1-9][0-9]{0,4}[.]webp$'
        ) as banner_widths"""

    async def list_exhibitions(
        self, limit: int, cursor: int, period: str = "all"
    ) -> list[Exhibition]:
        end = "coalesce(event_ends_at,event_at + interval '24 hours')"
        condition = {"upcoming": "event_at > now()", "current": f"event_at <= now() and {end} > now()", "past": f"{end} <= now()"}.get(
            period, "true"
        )
        if period == "featured":
            # Apply the homepage fallback before paging. A longer event may end
            # more recently than an event which started later.
            condition = f"""case when exists (select 1 from exhibitions where {end} > now())
                then {end} > now()
                else exhibition_id = (select exhibition_id from exhibitions
                    order by {end} desc, event_at desc, exhibition_id desc limit 1)
                end"""
        order = "asc" if period in ("upcoming", "current") else "desc"
        rows = (
            (
                await self.session.execute(
                    text(
                        f"select *{self._banner_columns()} from exhibitions where {condition} order by event_at {order},exhibition_id {order} limit :limit offset :cursor"
                    ),
                    {"limit": limit, "cursor": cursor},
                )
            )
            .mappings()
            .all()
        )
        return [self.exhibition(row) for row in rows]

    async def get(self, exhibition_id: UUID) -> Exhibition:
        row = (
            (
                await self.session.execute(
                    text(f"select *{self._banner_columns()} from exhibitions where exhibition_id=:id"),
                    {"id": exhibition_id},
                )
            )
            .mappings()
            .first()
        )
        if row is None:
            raise ExhibitionError(404, "Exhibition not found.")
        return self.exhibition(row)

    async def college_mismatch(self, user_id: UUID, exhibition_id: UUID) -> bool:
        # Explain a failed, targeted eligibility lookup during the submission window.
        return bool(await self.session.scalar(text("""
            select exists (
                select 1 from exhibitions e join user_profiles p on p.user_id=:user
                where e.exhibition_id=:id and e.allowed_colleges is not null
                  and e.participation_opens_at <= now() and now() < e.participation_closes_at
                  and not (p.college = any(e.allowed_colleges))
            )
        """), {"user": user_id, "id": exhibition_id}))

    async def eligible(
        self,
        user_id: UUID,
        limit: int,
        cursor: int,
        exhibition_id: UUID | None = None,
    ) -> list[Exhibition]:
        params = {
            "user": user_id,
            "id": exhibition_id,
            "limit": limit,
            "cursor": cursor,
        }
        rows = (
            (
                await self.session.execute(
                    text(f"""
            select e.* from exhibitions e
            where e.participation_opens_at <= now() and now() < e.participation_closes_at
            and e.event_at > now() and (cast(:id as uuid) is null or e.exhibition_id=:id)
            and (e.allowed_colleges is null or exists (
                select 1 from user_profiles p where p.user_id=:user and p.college=any(e.allowed_colleges)))
            and exists(select 1 from user_accounts where user_id=:user
                and is_active and account_status='active' and email_verified_at is not null
                and {_STUDENT_SQL} and (not participation_blocked or inkfig_internal.block_until(user_id,'participation')<=statement_timestamp()))
            and not exists(select 1 from exhibition_blocks b where b.exhibition_id=e.exhibition_id and b.user_id=:user and coalesce(inkfig_internal.block_until(b.user_id,'single',b.exhibition_id),'infinity')>statement_timestamp())
            and (select count(*) from exhibition_submissions s where s.exhibition_id=e.exhibition_id and s.user_id=:user and s.status in ('pending','approved')) < 10
            order by e.event_at,e.exhibition_id limit :limit offset :cursor
        """),
                    params,
                )
            )
            .mappings()
            .all()
        )
        return [self.exhibition(row) for row in rows]

    async def check_capacity(self, exhibition_id: UUID, user_id: UUID) -> None:
        count = await self.session.scalar(
            text("""select count(*) from exhibition_submissions
            where exhibition_id=:id and user_id=:user and status in ('pending','approved')"""),
            {"id": exhibition_id, "user": user_id},
        )
        if count is not None and count >= 10:
            raise ExhibitionError(
                409,
                "You can have at most 10 pending or approved works in this exhibition.",
            )

    async def save(
        self, user_id: UUID, data: ExhibitionInput, exhibition_id: UUID | None,
        *, new_id: UUID | None = None, logo_path: str | None = None,
    ) -> Exhibition:
        params = {**data.model_dump(), "creator": user_id, "id": exhibition_id,
                  "new_id": new_id, "logo_path": logo_path,
                  "change_colleges": "allowed_colleges" in data.model_fields_set}
        if exhibition_id:
            if await self.session.scalar(text("""
                select exists(select 1 from exhibitions where exhibition_id=:id
                  and event_ends_at<=statement_timestamp()
                  and (event_at is distinct from :event_at or event_ends_at is distinct from :event_ends_at))
            """), params):
                raise ExhibitionError(409, "A finished exhibition cannot be rescheduled.")
            statement = """update exhibitions set name=:name,description=:description,event_at=:event_at,event_ends_at=:event_ends_at,
                participation_opens_at=:participation_opens_at,participation_closes_at=:participation_closes_at,
                allowed_colleges=case when :change_colleges then cast(:allowed_colleges as text[]) else allowed_colleges end,
                updated_at=now() where exhibition_id=:id returning *"""
        else:
            statement = """insert into exhibitions(exhibition_id,logo_path,creator_user_id,name,description,event_at,event_ends_at,participation_opens_at,participation_closes_at,allowed_colleges)
                values(coalesce(cast(:new_id as uuid),gen_random_uuid()),:logo_path,:creator,:name,:description,:event_at,:event_ends_at,:participation_opens_at,:participation_closes_at,cast(:allowed_colleges as text[])) returning *"""
        row = (await self.session.execute(text(statement), params)).mappings().first()
        if row is None:
            raise ExhibitionError(404, "Exhibition not found.")
        result = self.exhibition(row)
        await self.session.commit()
        if exhibition_id:
            await notify_media_change(exhibition=exhibition_id)
        return result

    async def lock(self, exhibition_id: UUID) -> None:
        found = await self.session.scalar(
            text(
                "select exhibition_id from exhibitions where exhibition_id=:id for update"
            ),
            {"id": exhibition_id},
        )
        if found is None:
            raise ExhibitionError(404, "Exhibition not found.")

    async def validate_upload(self, exhibition_id: UUID, user_id: UUID) -> None:
        if not await self.allowed(user_id, "exhibitions.participate"):
            raise ExhibitionError(403, "You do not have permission to perform this action.")
        await self.lock(exhibition_id)
        # A shared lock serializes final admission with an administrator changing this flag.
        admission = await self.session.scalar(text(f"""
            SELECT CASE
                WHEN NOT ({_STUDENT_SQL}) THEN 'not_student'
                WHEN EXISTS (SELECT 1 FROM exhibitions e WHERE e.exhibition_id=:id
                    AND e.allowed_colleges IS NOT NULL AND NOT EXISTS (
                        SELECT 1 FROM user_profiles p WHERE p.user_id=:user
                          AND p.college=ANY(e.allowed_colleges) FOR SHARE
                    )) THEN 'college_mismatch'
                WHEN NOT participation_blocked
                     OR inkfig_internal.block_until(user_id,'participation')<=statement_timestamp()
                THEN 'allowed' ELSE 'blocked' END
            FROM user_accounts
            WHERE user_id=:user AND is_active AND account_status='active'
              AND email_verified_at IS NOT NULL FOR SHARE
        """), {"user": user_id, "id": exhibition_id})
        if admission == "college_mismatch":
            raise ExhibitionError(403, "Your college is not eligible to submit work to this exhibition.")
        if admission == "not_student":
            raise ExhibitionError(403, "Only student accounts can participate in exhibitions.")
        if admission != "allowed":
            raise ExhibitionError(403, "Participation in all exhibitions is blocked for this account.")
        params = {"id": exhibition_id, "user": user_id}
        opened = await self.session.scalar(
            text(
                "select participation_opens_at <= clock_timestamp() and clock_timestamp() < least(participation_closes_at, event_at) from exhibitions where exhibition_id=:id"
            ),
            params,
        )
        if not opened:
            raise ExhibitionError(409, "Participation is not open.")
        blocked = await self.session.scalar(
            text(
                "select exists(select 1 from exhibition_blocks b where exhibition_id=:id and user_id=:user and coalesce(inkfig_internal.block_until(b.user_id,'single',b.exhibition_id),'infinity')>statement_timestamp())"
            ),
            params,
        )
        if blocked:
            raise ExhibitionError(
                403, "You are blocked from participating in this exhibition."
            )
        await self.check_capacity(exhibition_id, user_id)
        verified = await self.session.scalar(text("""
            select exists (
                select 1 from inkfig_internal.exhibition_participation_verifications v
                join public.user_accounts a on a.user_id=v.user_id
                where v.user_id=:user and v.exhibition_id=:id
                and v.email_fingerprint=inkfig_internal.participation_fingerprint(
                    a.user_id, a.email, a.email_verified_at)
            )
        """), params)
        if not verified:
            raise ExhibitionError(403, "Verify your university email to participate in this exhibition.")

    async def attempts(self, exhibition: UUID, source: UUID, owner: UUID | None) -> list[SubmissionAttempt]:
        return await resubmissions.attempts(self, exhibition, source, owner)

    async def resubmit(self, exhibition: UUID, source: UUID, owner: UUID, data: UpdateWorkRequest) -> UUID:
        return await resubmissions.reuse_media(self, exhibition, source, owner, data)

    async def require_rejected(self, exhibition: UUID, user: UUID, source: UUID) -> RowMapping:
        if not await self.allowed(user, "works.upload"):
            raise ExhibitionError(403, "You do not have permission to perform this action.")
        row = (await self.session.execute(text("""
            select s.status,s.allow_resubmission,s.attempt_number,w.work_id,w.storage_path,w.storage_bucket,w.media,
                   exists(select 1 from inkfig_internal.exhibition_media_deletions d where d.work_id=w.work_id) media_removed,
                   exists(select 1 from exhibition_submissions c where c.resubmitted_from_id=s.submission_id) superseded
            from exhibition_submissions s join works w on w.work_id=s.work_id and w.owner_user_id=s.user_id
            where s.submission_id=:sid and s.exhibition_id=:eid and s.user_id=:uid and w.status='published'
            for update of s, w
        """), {"sid": source, "eid": exhibition, "uid": user})).mappings().first()
        if row is None:
            raise ExhibitionError(404, "Submission not found.")
        if row["status"] != "rejected" or row["superseded"]:
            raise ExhibitionError(409, "Only the latest rejected attempt can be resubmitted.")
        if not row["allow_resubmission"]:
            raise ExhibitionError(409, "Resubmission is not allowed for this entry.")
        return row

    async def metadata_changed(self, previous: UUID, current: UUID) -> bool:
        return bool(await self.session.scalar(text("""
            with info as (
                select w.work_id, trim(w.title) title, trim(coalesce(w.description,'')) description,
                       w.type_id, w.secondary_type_id,
                       (select jsonb_agg(jsonb_build_array(l.url, trim(coalesce(l.label,''))) order by l.position)
                        from work_links l where l.work_id=w.work_id) links
                from works w where w.work_id in (:old,:new)
            )
            select (p.title,p.description,p.type_id,p.secondary_type_id,p.links) is distinct from
                   (c.title,c.description,c.type_id,c.secondary_type_id,c.links)
            from info p, info c where p.work_id=:old and c.work_id=:new
        """), {"old": previous, "new": current}))

    async def _queue_web_check(self, work_id: UUID, *, reuse_from: UUID | None = None) -> None:
        if self.web_detection:
            if reuse_from is not None:
                # A text-only revision is not a new upload. Never scan an older file.
                await self.session.execute(text("""
                    insert into inkfig_internal.exhibition_web_checks(work_id, status, sources)
                    select w.work_id, c.status, c.sources from public.works w
                    join public.exhibition_submissions s on s.submission_id=:previous
                        and s.exhibition_id=w.upload_exhibition_id and s.user_id=w.owner_user_id
                    join inkfig_internal.exhibition_web_checks c on c.work_id=s.work_id
                    where w.work_id=:id and w.mime_type like 'image/%'
                      and c.status in ('matched','clear')
                    on conflict (work_id) do nothing
                """), {"id": work_id, "previous": reuse_from})
                return
            await self.session.execute(text("""
                insert into inkfig_internal.exhibition_web_checks(work_id)
                select work_id from public.works where work_id=:id
                  and upload_exhibition_id is not null and mime_type like 'image/%'
                on conflict (work_id) do nothing
            """), {"id": work_id})

    async def stage_upload_submission(self, exhibition_id: UUID, user_id: UUID, work_id: UUID,
                                      *, reused: bool = False) -> UUID:
        await self.validate_upload(exhibition_id, user_id)
        source = await self.session.scalar(text("""
            select resubmission_source_id from works where work_id=:work and owner_user_id=:owner
              and upload_exhibition_id=:eid and status='draft'
        """), {"work": work_id, "owner": user_id, "eid": exhibition_id})
        if source:
            parent = await self.require_rejected(exhibition_id, user_id, source)
            new_id = await self.session.scalar(text("""
                insert into exhibition_submissions(exhibition_id, work_id, user_id, resubmitted_from_id,
                                                    attempt_number, media_replaced)
                values (:eid,:work,:owner,:source,:attempt,:replaced)
                on conflict do nothing returning submission_id
            """), {"eid": exhibition_id, "work": work_id, "owner": user_id, "source": source,
                   "attempt": parent["attempt_number"] + 1, "replaced": not reused})
            if new_id is None:
                raise ExhibitionError(409, "Only the latest rejected attempt can be resubmitted.")
            await self._queue_web_check(work_id, reuse_from=source if reused else None)
            return new_id
        submission = await self.session.scalar(
            text("""insert into exhibition_submissions(exhibition_id, work_id, user_id)
                select upload_exhibition_id, work_id, owner_user_id from works
                where work_id=:work and owner_user_id=:user
                and upload_exhibition_id=:id and status='draft'
                returning submission_id"""),
            {"id": exhibition_id, "work": work_id, "user": user_id},
        )
        if submission is None:
            raise ExhibitionError(409, "Start a new upload from the exhibition to participate.")
        await self._queue_web_check(work_id)
        return submission

    async def participant_counts(self, exhibition_id: UUID, owner: UUID) -> dict[str, int]:
        row = (await self.session.execute(text("""
            select count(*) as current,
                   (select count(*) from exhibition_submission_history h
                    where h.exhibition_id=:id and h.participant_id=:owner) as history
            from exhibition_submissions s join works w on w.work_id=s.work_id
            join user_accounts a on a.user_id=s.user_id
            where s.exhibition_id=:id and s.user_id=:owner
              and not exists(select 1 from exhibition_submission_history h where h.submission_id=s.submission_id and h.action='expired')
              and s.status in ('pending','approved')
              and a.account_status='active' and w.status='published'
        """), {"id": exhibition_id, "owner": owner})).one()
        return dict(row._mapping)

    async def review_counts(self, exhibition_id: UUID) -> dict[str, int]:
        row = (await self.session.execute(text("""
            select count(*) filter(where s.status='pending') pending,
                   count(*) filter(where s.withdrawal_status='pending') withdrawals,
                   (select count(*) from exhibition_submission_history where exhibition_id=:id) history
            from exhibition_submissions s join works w on w.work_id=s.work_id
            join user_accounts a on a.user_id=s.user_id
            where s.exhibition_id=:id
              and not exists(select 1 from full_exhibition_blocks b where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)
              and not exists(select 1 from exhibition_submission_history h where h.submission_id=s.submission_id and h.action='expired')
              and a.account_status='active' and w.status='published'
        """), {"id": exhibition_id})).one()
        return dict(row._mapping)

    async def record_decision(
        self, submission: UUID, actor: UUID, action: str, reason: str | None,
    ) -> None:
        await self.session.execute(text("""
            insert into exhibition_submission_history
              (exhibition_id,submission_id,work_id,participant_id,actor_id,work_title,action,reason,request_reason)
            select s.exhibition_id,s.submission_id,s.work_id,s.user_id,:actor,w.title,:action,:reason,
                   case when :withdrawal then s.withdrawal_reason end
            from exhibition_submissions s join works w using(work_id)
            where s.submission_id=:submission
        """), {"submission": submission, "actor": actor, "action": action, "reason": reason,
               "withdrawal": action.startswith("withdrawal_")})

    async def remove_work(self, exhibition_id: UUID, work_id: UUID, actor: UUID, reason: str) -> None:
        await self.lock(exhibition_id)
        row = (await self.session.execute(text("""
            update exhibition_submissions set status='removed', withdrawal_status=null
            where exhibition_id=:id and work_id=:work and status='approved'
            returning submission_id, user_id
        """), {"id": exhibition_id, "work": work_id})).first()
        if row is None:
            raise ExhibitionError(409, "Only approved exhibition works can be removed.")
        await self.record_decision(row.submission_id, actor, "work_removed", reason)
        await self.decision_notification(exhibition_id, row.submission_id, actor,
                                         "submission_removed", reason, f"removed:{row.submission_id}")
        await self.session.commit()
        await notify_media_change(submission=row.submission_id)
        await media_erasure.wake(self.session, self.works)
        await publish_exhibition_updates(self.session, exhibition_id, row.user_id, notification=True)

    async def submissions(
        self,
        exhibition_id: UUID,
        viewer: UUID | None,
        scope: str,
        limit: int,
        cursor: int,
        status: str | None = None,
    ) -> list[Submission]:
        if scope != "public":
            await self._finalize_closed()
        condition = (
            "s.status='approved' and exists(select 1 from exhibitions e where e.exhibition_id=s.exhibition_id and e.event_at <= now())"
            if scope == "public"
            else "s.user_id=cast(:viewer as uuid)"
            if scope == "mine"
            else "true"
        )
        source = "exhibition_submissions"
        works = "inkfig_internal.visible_works" if scope == "public" else "public.works"
        sort = "s.created_at desc,s.submission_id desc"
        filter_field = "s.status"
        history = scope in ("history", "my_history")
        if scope == "current":
            condition = "s.user_id=cast(:viewer as uuid) and s.status in ('pending','approved')"
            filter_field = "(case when s.status='approved' and s.withdrawal_status='pending' then 'withdrawal_pending' else s.status end)"
        if scope == "withdrawals":
            condition = "s.status='approved' and s.withdrawal_status='pending'"
            sort = "s.withdrawal_requested_at desc,s.submission_id desc"
        if scope == "manage" and status is None:
            condition = "s.status not in ('removed','withdrawn','expired')"
        if scope in ("withdrawals", "manage"):
            condition += """ and (s.status<>'pending' and s.withdrawal_status is distinct from 'pending'
                or not exists(select 1 from full_exhibition_blocks b where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id))"""
        if not history and scope != "public":
            condition += """ and not exists(select 1 from exhibition_submission_history h
                where h.submission_id=s.submission_id and h.action='expired')"""
        if scope == "mine":
            source = """(
                select s.submission_id, s.exhibition_id, s.work_id, s.user_id, s.status,
                       s.rejection_reason, s.created_at, s.withdrawal_status,
                       s.withdrawal_reason, s.withdrawal_requested_at, s.withdrawal_review_reason,
                       h.reason removal_reason, s.allow_resubmission
                from exhibition_submissions s
                left join exhibition_submission_history h on h.submission_id=s.submission_id and h.action='work_removed'
                where s.exhibition_id=:id and s.user_id=cast(:viewer as uuid)
                  and s.status not in ('withdrawn','expired')
                union all
                select h.submission_id,h.exhibition_id,h.work_id,h.participant_id,'removed',
                       null,h.created_at,null,h.request_reason,null,h.reason,null,null
                from exhibition_submission_history h
                where h.exhibition_id=:id and h.participant_id=cast(:viewer as uuid)
                  and h.action='withdrawal_approved'
                  and not exists(select 1 from exhibition_submissions x where x.submission_id=h.submission_id)
            )"""
        if history:
            # Scope before ordering and pagination. A decision always has its own
            # date and reasons, even when the submission was later removed.
            source = f"""(
                select h.history_id,h.action,h.created_at,h.submission_id,h.exhibition_id,h.work_id,
                       h.participant_id user_id,{"actor.full_name" if scope == "history" else "null::text"} actor_name,h.work_title,
                       case when h.action='expired' then 'removed' else coalesce(current_entry.status,'removed') end status,
                       case when h.action='submission_rejected' then h.reason end rejection_reason,
                       case when h.action='submission_rejected' then current_entry.allow_resubmission end allow_resubmission,
                       case when h.action='work_removed' then h.reason end removal_reason,
                       h.request_reason withdrawal_reason,
                       case when h.action='withdrawal_rejected' then 'rejected' end withdrawal_status,
                       case when h.action like 'withdrawal_%' then h.reason end withdrawal_review_reason
                from exhibition_submission_history h
                {"left join user_profiles actor on actor.user_id=h.actor_id" if scope == "history" else ""}
                left join exhibition_submissions current_entry on current_entry.submission_id=h.submission_id
                where h.exhibition_id=:id
                  {"and h.participant_id=cast(:viewer as uuid)" if scope == "my_history" else ""}
            )"""
            sort = "s.created_at desc,s.history_id desc"
            filter_field = "s.action"
        # Keep the decision readable if separate site-wide moderation later
        # deletes the artwork. Only active, published media can be previewed.
        restrictions = ""
        if scope in ("manage", "history", "withdrawals"):
            restrictions = """
                (select jsonb_agg(info) from (
                   select 'single' scope,b.level,b.reason,staff.full_name actor,b.created_at,
                          inkfig_internal.block_until(b.user_id,'single',b.exhibition_id) expires_at
                   from exhibition_blocks b left join user_profiles staff on staff.user_id=b.blocked_by
                   where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id and coalesce(inkfig_internal.block_until(b.user_id,'single',b.exhibition_id),'infinity')>statement_timestamp()
                   union all
                   select 'participation',case when a.participation_full then 'full' else 'participation' end,
                          a.participation_reason,(select full_name from user_profiles where user_id=a.participation_updated_by),
                          a.participation_updated_at,inkfig_internal.block_until(a.user_id,'participation')
                   where a.participation_blocked and coalesce(inkfig_internal.block_until(a.user_id,'participation'),'infinity')>statement_timestamp()
                ) info) restrictions,"""
        join = "left join" if history else "join"
        rows = (
            (
                await self.session.execute(
                    text(f"""
            select s.*,w.title,w.description,w.storage_path,w.storage_bucket,w.media,w.video_duration_ms,w.upload_exhibition_id,
                   {"exists(select 1 from inkfig_internal.exhibition_media_deletions d where d.work_id=w.work_id)" if scope != "public" else "false"} as media_removed,t.name_en type_name_en,t.name_ar type_name_ar,p.full_name artist_name,
                   {"lineage.resubmitted_from_id, coalesce(lineage.attempt_number,1) attempt_number, child.submission_id next_submission_id," if scope == "mine" or history else ""}
                   a.account_status as participant_status,{restrictions}
                   {"exists(select 1 from full_exhibition_blocks b where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id) suspended," if scope in ("mine","current","manage","withdrawals","history") else ""}
                   {"exists(select 1 from exhibition_blocks b where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id and coalesce(inkfig_internal.block_until(b.user_id,'single',b.exhibition_id),'infinity')>statement_timestamp()) as blocked_in_exhibition," if scope in ("manage", "history", "withdrawals") else ""}
                   case when s.status='removed' then '{{}}'::jsonb
                        else {rating_state_sql()} end as rating,
                   {exhibition_media_sql("s.work_id", "s.exhibition_id")} as watermark_prefix,
                   p.avatar_object_path as artist_avatar_path,
                   {_DUPLICATE_MATCH if scope == "manage" else ""}
                   {_WEB_MATCH if scope == "manage" and self.web_detection else ""}
                   {"exists(select 1 from public.work_content_reviews r where r.work_id=s.work_id and r.scope='exhibition' and r.status='pending')" if scope == "manage" else "false"} as possible_explicit_content,
                   {"(select video_timestamp_ms from public.work_content_reviews r where r.work_id=s.work_id and r.scope='exhibition' and r.status='pending')" if scope == "manage" else "null"} as content_flag_timestamp_ms
                   from {source} s
            {"left join exhibition_submissions lineage on lineage.submission_id=s.submission_id left join exhibition_submissions child on child.resubmitted_from_id=lineage.submission_id" if scope == "mine" or history else ""}
            {join} {works} w on w.work_id=s.work_id and w.status='published'
            {join} user_profiles p on p.user_id=s.user_id
            {join} work_types t on t.type_id=w.type_id
            {join} user_accounts a on a.user_id=s.user_id
            {join} user_accounts owner on owner.user_id=w.owner_user_id
            join exhibitions e on e.exhibition_id=s.exhibition_id
            where s.exhibition_id=:id and {condition}
            {"and a.account_status='active'" if not history else ""}
            and (cast(:status as text) is null or {filter_field}=:status)
            {"and not exists(select 1 from full_exhibition_blocks b where b.exhibition_id=s.exhibition_id and b.user_id=s.user_id)" if scope == "public" else ""}
            order by {sort} limit :limit offset :cursor
        """),
                    {
                        "id": exhibition_id,
                        "viewer": viewer,
                        "limit": limit,
                        "cursor": cursor,
                        "status": status,
                    },
                )
            )
            .mappings()
            .all()
        )
        private = await private_submission_media(self.works, rows) if scope != "public" else {}
        result = []
        for row in rows:
            data = dict(row)
            avatar_path = data.pop("artist_avatar_path", None)
            if not history and (scope != "mine" or row["status"] != "rejected"):
                data.pop("allow_resubmission", None)
            if scope == "public":
                data.pop("resubmitted_from_id", None)
                data.pop("attempt_number", None)
                for key in (
                    "withdrawal_status",
                    "withdrawal_reason",
                    "withdrawal_requested_at",
                    "withdrawal_review_reason",
                ):
                    data[key] = None
            if history:
                data["title"] = data.pop("work_title")
                for key in ("description", "artist_name", "type_name_en", "type_name_ar"):
                    data[key] = data[key] or ""
            if scope == "my_history":
                data["status"] = {
                    "submission_approved": "approved", "submission_rejected": "rejected",
                    "withdrawal_approved": "deleted", "withdrawal_rejected": "approved",
                    "work_removed": "deleted", "expired": "expired", "withdrawn": "withdrawn",
                }[row["action"]]
                data["archived_preview"] = data["status"] == "deleted"
            available = not row.get("media_removed") and bool(row["storage_path"]) and (not history or data.get("participant_status") == "active")
            if not available:
                data.pop("web_check", None)
                data["description"] = ""
            media: dict[str, Any] = private.get(row["storage_path"]) or delivery_media(self.works, row["storage_path"], row.get("watermark_prefix"), row.get("media")) if available else {
                "image_url": "", "video_url": None,
            }
            if not media["video_url"]:
                data["video_duration_ms"] = None
            if scope == "mine" and row["status"] == "removed":
                data["status"] = "deleted"
                data["archived_preview"] = True
                if data.get("removal_reason"):
                    data["withdrawal_reason"] = data["withdrawal_review_reason"] = None
            result.append(
                Submission(
                    artwork_available=available,
                    exhibition_upload=row["upload_exhibition_id"] is not None,
                    **data,
                    image_url=media["image_url"],
                    preview_sizes=(media.get("media") or {}).get("sizes"),
                    video_url=media["video_url"],
                    artist_avatar_url=self.works.profile_avatar_url(avatar_path),
                )
            )
        return result

    async def lock_pending_edit(self, submission: UUID, work: UUID, owner: UUID) -> tuple[UUID, UUID | None]:
        """Lock in the same order as review and withdrawal, before the work row."""
        params = {"submission": submission, "work": work, "owner": owner}
        exhibition = await self.session.scalar(text("""
            select e.exhibition_id from exhibitions e
            join exhibition_submissions s on s.exhibition_id=e.exhibition_id
            join works w on w.work_id=s.work_id and w.upload_exhibition_id=e.exhibition_id
            where s.submission_id=:submission and s.work_id=:work
              and s.user_id=:owner and w.owner_user_id=:owner
            for update of e
        """), params)
        if exhibition is None:
            raise ExhibitionError(404, "Submission not found.")
        row = (await self.session.execute(text("""
            select s.status, case when not s.media_replaced then parent.work_id end as previous_work
            from exhibition_submissions s
            left join exhibition_submissions parent on parent.submission_id=s.resubmitted_from_id
            where s.submission_id=:submission and s.exhibition_id=:id
              and s.work_id=:work and s.user_id=:owner
            for update of s
        """), {**params, "id": exhibition})).mappings().first()
        if row is None or row["status"] != "pending":
            raise ExhibitionError(409, "This submission has already been reviewed.")
        await self._assert_request_active(exhibition, owner, submission)
        if not await self.allowed(owner, "exhibitions.participate"):
            raise ExhibitionError(403, "You do not have permission to perform this action.")
        return exhibition, row["previous_work"]

    async def _assert_request_active(self, exhibition: UUID, participant: UUID, submission: UUID) -> None:
        params = {"id": exhibition, "user": participant, "submission": submission}
        # The event lock serializes local changes. Hold a shared account lock against global changes.
        await self.session.scalar(text("select user_id from user_accounts where user_id=:user for share"), params)
        if await self.session.scalar(text("""
            select exists(select 1 from full_exhibition_blocks where exhibition_id=:id and user_id=:user)
              or exists(select 1 from exhibition_submission_history where submission_id=:submission and action='expired')
              or exists(select 1 from exhibition_submissions s join exhibitions e using(exhibition_id)
                        where s.submission_id=:submission and s.status='pending'
                          and coalesce(e.event_ends_at,e.event_at+interval '24 hours')<=clock_timestamp())
        """), params):
            raise ExhibitionError(409, "This request is suspended or expired.")

    async def review(
        self,
        exhibition_id: UUID,
        submission_id: UUID,
        actor: UUID,
        status: str,
        reason: str | None,
        delete_media: bool = False,
        allow_resubmission: bool | None = None,
    ) -> None:
        await self.lock(exhibition_id)
        previous = (await self.session.execute(text(
            """select s.work_id,user_id,status,rejection_reason,withdrawal_status,allow_resubmission,
                      exists(select 1 from inkfig_internal.exhibition_media_deletions d where d.work_id=s.work_id) media_removed
               from exhibition_submissions s where exhibition_id=:id and submission_id=:submission for update"""
        ), {"id": exhibition_id, "submission": submission_id})).mappings().first()
        if previous is None:
            raise ExhibitionError(404, "Submission not found.")
        await self._assert_request_active(exhibition_id, previous["user_id"], submission_id)
        if (status == "rejected") != (allow_resubmission is not None):
            raise ExhibitionError(422, "Choose whether to allow resubmission when rejecting an entry.")
        if delete_media and status != "rejected":
            raise ExhibitionError(422, "Files can only be deleted when rejecting a submission.")
        if (previous["status"] == status and previous["rejection_reason"] == (reason if status == "rejected" else None)
                and bool(previous.get("media_removed")) == delete_media
                and bool(previous.get("allow_resubmission")) == bool(allow_resubmission)):
            return
        if previous["status"] != "pending":
            raise ExhibitionError(409, "This submission has already been reviewed.")
        if delete_media:
            await rejected_media.enqueue(self.session, self.works, exhibition_id, submission_id)
        found = await self.session.scalar(
            text("""update exhibition_submissions set status=cast(:status as varchar),rejection_reason=:reason,
            allow_resubmission=:allow_resubmission,
            reviewer_user_id=:actor,reviewed_at=clock_timestamp()
            where exhibition_id=:id and submission_id=:submission and status='pending'
              and exists(select 1 from exhibitions where exhibition_id=:id
                and clock_timestamp()<coalesce(event_ends_at,event_at+interval '24 hours'))
            returning reviewed_at"""),
            {
                "id": exhibition_id,
                "submission": submission_id,
                "actor": actor,
                "status": status,
                "reason": reason if status == "rejected" else None,
                "allow_resubmission": bool(allow_resubmission),
            },
        )
        if found is None:
            raise ExhibitionError(409, "This submission has expired.")
        await self.session.execute(text("""
            UPDATE public.work_content_reviews r
            SET status=:status, reviewed_at=now(), reviewer_id=:actor
            FROM public.exhibition_submissions s
            WHERE s.exhibition_id=:id AND s.submission_id=:submission AND r.work_id=s.work_id
              AND r.scope='exhibition' AND r.status='pending'
        """), {"id": exhibition_id, "submission": submission_id, "status": status, "actor": actor})
        decision = f"submission_{status}"
        reason = reason if status == "rejected" else None
        await self.record_decision(submission_id, actor, decision, reason)
        await self.decision_notification(exhibition_id, submission_id, actor, decision, reason, f"submission:{submission_id}:{status}:{found}")
        await self.session.commit()
        if delete_media:
            await rejected_media.cleanup(self.session, self.works, previous["work_id"])
        await notify_media_change(submission=submission_id)
        await publish_exhibition_updates(self.session, exhibition_id, previous["user_id"], notification=True)

    async def withdraw(
        self, exhibition_id: UUID, submission_id: UUID, actor: UUID, reason: str | None
    ) -> None:
        await self.lock(exhibition_id)
        params = {
            "id": exhibition_id,
            "submission": submission_id,
            "actor": actor,
            "reason": reason,
        }
        row = (
            (
                await self.session.execute(
                    text(
                        "select status,withdrawal_status from exhibition_submissions where exhibition_id=:id and submission_id=:submission and user_id=:actor for update"
                    ),
                    params,
                )
            )
            .mappings()
            .first()
        )
        if row is None:
            raise ExhibitionError(404, "Submission not found.")
        await self._assert_request_active(exhibition_id, actor, submission_id)
        if row["status"] == "pending":
            changed = await self.session.scalar(text("""
                update exhibition_submissions set status='withdrawn'
                where submission_id=:submission and status='pending'
                  and exists(select 1 from exhibitions where exhibition_id=:id
                    and clock_timestamp()<coalesce(event_ends_at,event_at+interval '24 hours'))
                returning submission_id
            """), params)
            if changed is None:
                raise ExhibitionError(409, "This submission has expired.")
            await self.record_decision(submission_id, actor, "withdrawn", None)
        elif row["status"] == "approved":
            if not reason or not 3 <= len(reason) <= 255:
                raise ExhibitionError(
                    422, "A deletion reason of 3 to 255 characters is required for approved works."
                )
            if row["withdrawal_status"] == "pending":
                raise ExhibitionError(409, "A deletion request is already pending.")
            await self.session.execute(
                text("""update exhibition_submissions set withdrawal_status='pending',
                withdrawal_reason=:reason,withdrawal_requested_at=now(),withdrawal_review_reason=null,
                withdrawal_reviewer_user_id=null,withdrawal_reviewed_at=null where submission_id=:submission"""),
                params,
            )
        else:
            raise ExhibitionError(
                409, "Only pending or approved submissions can be withdrawn."
            )
        await self.session.commit()
        if row["status"] == "pending":
            await notify_media_change(submission=submission_id)
        await publish_exhibition_updates(self.session, exhibition_id, actor)

    async def review_withdrawal(
        self,
        exhibition_id: UUID,
        submission_id: UUID,
        actor: UUID,
        status: str,
        reason: str | None,
    ) -> None:
        await self.lock(exhibition_id)
        params = {
            "id": exhibition_id,
            "submission": submission_id,
            "actor": actor,
            "reason": reason,
        }
        record = (await self.session.execute(
            text(
                "select user_id,withdrawal_requested_at from exhibition_submissions where exhibition_id=:id and submission_id=:submission and status='approved' and withdrawal_status='pending' for update"
            ),
            params,
        )).mappings().first()
        if record is None:
            raise ExhibitionError(409, "No pending deletion request was found.")
        await self._assert_request_active(exhibition_id, record["user_id"], submission_id)
        await self.record_decision(submission_id, actor, f"withdrawal_{status}", reason)
        await self.decision_notification(exhibition_id, submission_id, actor, f"withdrawal_{status}", reason, f"withdrawal:{submission_id}:{record['withdrawal_requested_at']}")
        await self.session.execute(
            text("""insert into exhibition_withdrawal_audits(exhibition_id,submission_id,work_id,user_id,reason,decision,review_reason,reviewer_user_id)
            select exhibition_id,submission_id,work_id,user_id,withdrawal_reason,:decision,:reason,:actor
            from exhibition_submissions where submission_id=:submission"""),
            {**params, "decision": status},
        )
        await self.session.execute(text("""
            update exhibition_submissions set
                status=case when :accepted then 'removed' else 'approved' end,
                withdrawal_status=case when :accepted then null else 'rejected' end,
                withdrawal_review_reason=:reason,withdrawal_reviewer_user_id=:actor,
                withdrawal_reviewed_at=clock_timestamp()
            where submission_id=:submission
        """), {**params, "accepted": status == "approved"})
        await self.session.commit()
        if status == "approved":
            await notify_media_change(submission=submission_id)
            await media_erasure.wake(self.session, self.works)
        await publish_exhibition_updates(self.session, exhibition_id, record["user_id"], notification=True)

    async def block(
        self, exhibition_id: UUID, user_id: UUID, actor: UUID, reason: str | None, level: str = "full",
        duration_hours: int | None = None,
    ) -> None:
        await self.lock(exhibition_id)
        params = {"id": exhibition_id, "user": user_id, "actor": actor, "reason": reason, "level": level}
        roles = (await self.session.execute(text("""
            select r.user_id,r.role_code from user_roles r
            where r.user_id in (:actor,:user) order by r.user_id for share
        """), params)).all()
        ranks = {"viewer": 0, "user": 1, "supervisor": 2, "admin": 3, "system_administrator": 4}
        rank = {row.user_id: ranks.get(row.role_code, -1) for row in roles}
        if user_id not in rank:
            raise ExhibitionError(404, "Account not found.")
        if rank.get(actor, -1) < 2 or rank[actor] <= rank[user_id] or rank[user_id] < 0:
            raise ExhibitionError(403, "You cannot manage restrictions for this account.")
        await self.session.scalar(text("select user_id from user_accounts where user_id=:user for update"), params)
        old = await self.session.scalar(text("""
            select level from exhibition_blocks where exhibition_id=:id and user_id=:user
        """), params) or "none"
        new = level if reason is not None else "none"
        if old == new and (new == "none" or await self.session.scalar(text("""
            select coalesce((select duration_hours is not distinct from cast(:hours as integer)
                and coalesce(expires_at,'infinity')>statement_timestamp() from inkfig_internal.restriction_history
                where current_block and user_id=:user and scope='single' and exhibition_id=:id),
                cast(:hours as integer) is null)
        """), {**params,"hours":duration_hours})):
            return
        if reason is None:
            await self.session.execute(text(
                "delete from exhibition_blocks where exhibition_id=:id and user_id=:user"
            ), params)
        else:
            await self.session.execute(text("""
                insert into exhibition_blocks(exhibition_id,user_id,blocked_by,reason,level)
                values(:id,:user,:actor,:reason,:level) on conflict(exhibition_id,user_id)
                do update set level=excluded.level,blocked_by=excluded.blocked_by,
                              reason=excluded.reason,created_at=clock_timestamp()
            """), params)
        await self.session.execute(text("""
            insert into inkfig_internal.restriction_history
              (user_id,actor_id,exhibition_id,scope,previous_level,new_level,reason,duration_hours)
            values(:user,:actor,:id,'single',:old,:new,:reason,:hours)
        """), {**params, "old": old, "new": new, "hours": duration_hours})
        await self.session.commit()
        await publish_exhibition_updates(self.session, exhibition_id, user_id, notification=True)

    async def participation_blocks(self, target: UUID, limit: int, cursor: int) -> list[dict[str, Any]]:
        rows = (await self.session.execute(text("""
            SELECT e.exhibition_id, e.name, e.event_at, b.reason,b.level,inkfig_internal.block_until(b.user_id,'single',b.exhibition_id) expires_at
            FROM exhibitions e LEFT JOIN exhibition_blocks b
              ON b.exhibition_id=e.exhibition_id AND b.user_id=:target and coalesce(inkfig_internal.block_until(b.user_id,'single',b.exhibition_id),'infinity')>statement_timestamp()
            ORDER BY (b.user_id IS NOT NULL) DESC, e.event_at DESC, e.exhibition_id
            LIMIT :limit OFFSET :cursor
        """), {"target": target, "limit": limit, "cursor": cursor})).mappings()
        return [dict(row) for row in rows]

    async def blocks(
        self, exhibition_id: UUID, limit: int, cursor: int
    ) -> list[dict[str, str]]:
        rows = (
            (
                await self.session.execute(
                    text("""select b.user_id,p.full_name,b.reason,b.level,
                    inkfig_internal.block_until(b.user_id,'single',b.exhibition_id) expires_at from exhibition_blocks b
            join user_profiles p on p.user_id=b.user_id where exhibition_id=:id and coalesce(inkfig_internal.block_until(b.user_id,'single',b.exhibition_id),'infinity')>statement_timestamp()
            order by b.created_at desc,b.user_id desc limit :limit offset :cursor"""),
                    {"id": exhibition_id, "limit": limit, "cursor": cursor},
                )
            )
            .mappings()
            .all()
        )
        return [
            {
                "user_id": str(r["user_id"]),
                "full_name": r["full_name"],
                "reason": r["reason"], "level": r["level"],
                **({"expires_at": r["expires_at"].isoformat()} if r["expires_at"] else {}),
            }
            for r in rows
        ]

    async def banner(self, exhibition_id: UUID, path: str | None, *, logo: bool = False, widths: list[int] | None = None) -> str | None:
        await self.lock(exhibition_id)
        column = "logo_path" if logo else "banner_path"
        sizes = "" if logo or self.banner_variants else ", r2_banner_widths=cast(:widths as integer[])"
        old = await self.session.scalar(
            text(f"select {column} from exhibitions where exhibition_id=:id"),
            {"id": exhibition_id},
        )
        await self.session.execute(
            text(
                f"update exhibitions set {column}=:path{sizes},updated_at=now() where exhibition_id=:id"
            ),
            {"id": exhibition_id, "path": path, "widths": widths},
        )
        await self.session.commit()
        if logo and path != old:
            await notify_media_change(exhibition=exhibition_id)
        return old
