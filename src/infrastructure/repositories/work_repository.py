from src.infrastructure.repositories.exhibition_media import delivery_media, exhibition_media_sql, public_media_sql, private_submission_media
from src.infrastructure.integrations.watermark_queue import notify_media_change
import json
from src.infrastructure.repositories import media_erasure
from collections.abc import Awaitable, Callable
import logging
import math
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import and_, delete, func, or_, select, text, update
from src.infrastructure.repositories.work_exhibition_sql import work_exhibitions_sql, has_work_exhibition_sql
from src.infrastructure.repositories.exhibition_rating_sql import work_rating_sql
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.content_review import (
    CONTENT_REJECTION_REASON, CONTENT_REVIEW_BUCKET, ContentReviewCounts, ContentReviewItem, ContentReviewStatus,
)
from src.entities.dto.exhibitions import ExhibitionError
from src.entities.dto.feed import FeedCardResponse, FeedPosition
from src.app.services.media_processing import timed
from src.entities.dto.media import ImageMedia
from src.entities.dto.video_screening import (
    VIDEO_SCREENING_POLICY, VideoFrameEmbedding, VideoReviewMatch, VideoScreeningCheckpoint,
)
from src.entities.dto.works import (
    CreateWorkUploadRequest,
    ModeratedWorkTarget,
    GalleryWallWork,
    UpdateWorkRequest,
    WorkResponse,
    WorkSearchResponse,
    WorkUploadState,
    WorkTypeResponse,
    CreateWorkTypeRequest,
    UpdateWorkTypeRequest,
    SaveWorkTypeGroupRequest,
    WorkTypeGroupResponse,
)
from src.infrastructure.db.postgres.models.work import (
    WorkDeletionAuditModel,
    WorkLikeModel,
    WorkLinkModel,
    WorkModel,
    WorkSaveModel,
    WorkTypeModel,
    WorkTypeGroupModel,
)
from src.infrastructure.integrations.notification_realtime import (
    publish_exhibition_updates,
    publish_notifications_changed,
)
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.exhibition_repository import SqlAlchemyExhibitionRepository
from src.infrastructure.repositories.work_tag_repository import SqlAlchemyWorkTagRepository
from src.entities.exceptions.works import (
    WorkTypeGroupNotEmptyError, WorkTypeGroupNotFoundError, WorkTypeGroupPermissionError,
    WorkTypeNotFoundError, WorkVideoIndexUnavailableError,
)
from src.entities.work_video_rules import (
    R2_PUBLISHED_BUCKET, R2_STAGING_BUCKET, R2_VIDEO_PREFIX, VIDEO_EXTENSIONS,
    VIDEO_SEARCH_MIN_SIMILARITY,
)


logger = logging.getLogger(__name__)


RETIRED_WORK_TYPE_CODES = ("audio", "games", "interactive", "vr-ar")

def work_category_filter(type_code: str, parameters: dict[str, object]) -> str:
    # Keep indexed UUID columns bare. The same predicate must apply before
    # pagination to feed candidates, selected cards, legacy lists and search.
    prefix, _, value = type_code.partition(":")
    if prefix in ("group", "id") and value:
        try:
            category_id = UUID(value)
        except ValueError:
            pass  # Treat unrelated legacy codes as ordinary text.
        else:
            if prefix == "group":
                parameters["group_id"] = category_id
                return """(t.group_id = :group_id or w.secondary_type_id in (
                    select type_id from work_types where group_id = :group_id
                ))"""
            parameters["type_id"] = category_id
            return "(w.type_id = :type_id or w.secondary_type_id = :type_id)"
    parameters["type_code"] = type_code
    return """(t.code = :type_code or w.secondary_type_id in (
        select type_id from work_types where code = :type_code
    ))"""


SECONDARY_CATEGORY_FIELDS = """w.secondary_type_id,
    secondary_type.name_en as secondary_type_name_en, secondary_type.name_ar as secondary_type_name_ar"""

SEARCH_PAGE_SQL = """
    with candidates as (
        select w.work_id, w.created_at, e.model_name,
               w.mime_type in ('video/mp4', 'video/webm') as is_video,
               1 - (e.embedding operator(extensions.<=>) cast(:embedding as extensions.vector)) as whole_score
        from work_embeddings e
        join inkfig_internal.visible_works w on w.work_id = e.work_id
        join work_types t on t.type_id = w.type_id
        join user_accounts a on a.user_id = w.owner_user_id and a.account_status = 'active'
        where {filters}
    ),
    scores as materialized (
        select c.work_id, c.created_at, c.is_video, c.whole_score,
               case when c.is_video then (
                   select max(1 - (
                       frame.embedding operator(extensions.<=>) cast(:embedding as extensions.vector)
                   ))
                   from public.work_video_frame_embeddings frame
                   where frame.work_id = c.work_id and frame.model_name = c.model_name
               ) end as best_frame_score
        from candidates c
        where c.whole_score >= case when c.is_video then cast(:video_min_similarity as double precision)
                                    else cast(:min_similarity as double precision) end
    ),
    page as (
        select work_id, created_at,
               case when best_frame_score is null then whole_score
                    else (whole_score + best_frame_score) / 2.0 end as similarity_score
        from scores
        where not is_video or best_frame_score is null
          or best_frame_score >= :video_min_similarity
        order by similarity_score desc, created_at desc, work_id desc
        limit :limit
        offset :offset
    )
"""


class SqlAlchemyWorkRepository:
    def __init__(self, session: AsyncSession, storage: SupabaseWorkStorage, *, web_detection: bool = False) -> None:
        self._session, self._storage = session, storage
        self._exhibitions = SqlAlchemyExhibitionRepository(session, storage, storage, web_detection=web_detection)

    async def save_media(self, work_id: UUID, media: ImageMedia) -> None:
        await self._session.execute(
            text("update works set media = cast(:media as jsonb) where work_id = :id"),
            {"id": work_id, "media": media.model_dump_json()},
        )
        await self._session.commit()

    async def list_feed_cards(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: FeedPosition | None,
        type_code: str | None,
        owner_id: UUID | None,
        *,
        ordered_ids: list[UUID] | None = None,
        as_of: datetime | None = None,
        exclude_ids: list[UUID] | None = None,
    ) -> list[FeedCardResponse]:
        filters = ["w.status = 'published'", "a.account_status = 'active'"]
        parameters: dict[str, object] = {"viewer": viewer_id, "limit": limit}
        if before is not None:
            filters.append("(w.created_at, w.work_id) < (:created_at, :work_id)")
            parameters.update(created_at=before.created_at, work_id=before.work_id)
        if type_code is not None:
            filters.append(work_category_filter(type_code, parameters))
        if owner_id is not None:
            filters.append("w.owner_user_id = :owner_id")
            parameters["owner_id"] = owner_id
        if viewer_id is not None and owner_id is None:
            # Recheck explicit dismissals for snapshots, chronological fallback and tail.
            filters.append("""not exists (select 1 from inkfig_internal.work_engagements g
                where g.user_id=:viewer and g.work_id=w.work_id and g.hidden_at is not null)""")
        sort = "w.created_at desc, w.work_id desc"
        result_sort = "page.created_at desc, page.work_id desc"
        if ordered_ids is not None:
            filters.append("w.work_id = any(cast(:ids as uuid[]))")
            parameters["ids"] = ordered_ids
            sort = "array_position(cast(:ids as uuid[]), w.work_id)"
            result_sort = "array_position(cast(:ids as uuid[]), page.work_id)"
        if as_of is not None:
            filters.append("coalesce(w.published_at, w.created_at) <= :as_of")
            parameters["as_of"] = as_of
        if exclude_ids is not None:
            filters.append("w.work_id <> all(cast(:exclude_ids as uuid[]))")
            parameters["exclude_ids"] = exclude_ids
        # Select a bounded page first; interaction counts only touch its artworks.
        statement = text(f"""
            with page as (
                select w.work_id, w.owner_user_id, w.type_id, w.title,
                       w.storage_path, w.mime_type, w.created_at, w.media, w.video_duration_ms,
                       t.name_en as type_name_en, t.name_ar as type_name_ar, {SECONDARY_CATEGORY_FIELDS}
                from inkfig_internal.visible_works w
                join work_types t on t.type_id = w.type_id
                left join work_types secondary_type on secondary_type.type_id = w.secondary_type_id
                join user_accounts a on a.user_id = w.owner_user_id
                where {" and ".join(filters)}
                order by {sort}
                limit :limit
            )
            select page.*,
                   {work_rating_sql("page.work_id")} as exhibition_rating,
                   {has_work_exhibition_sql("page.work_id")} as has_exhibition,
                   {public_media_sql("page.work_id")} as watermark_prefix,
                   coalesce(p.full_name, 'InkFig artist') as artist_name,
                   p.avatar_object_path as artist_avatar_path,
                   (select count(*) from work_likes l
                    join user_accounts la on la.user_id = l.user_id
                    where l.work_id = page.work_id and la.account_status = 'active') as like_count,
                   exists (select 1 from work_likes l where l.work_id = page.work_id
                           and l.user_id = cast(:viewer as uuid)) as liked_by_me,
                   exists (select 1 from work_saves s where s.work_id = page.work_id
                           and s.user_id = cast(:viewer as uuid)) as saved_by_me
            from page left join user_profiles p on p.user_id = page.owner_user_id
            order by {result_sort}
        """)
        rows = (await self._session.execute(statement, parameters)).mappings()
        return [
            FeedCardResponse(
                **{key: value for key, value in row.items() if key not in ("storage_path", "artist_avatar_path", "media", "watermark_prefix")},
                artist_avatar_url=self._storage.profile_avatar_url(row.artist_avatar_path),
                **delivery_media(self._storage, row.storage_path, row.get("watermark_prefix"), row.media),
            )
            for row in rows
        ]

    async def list_types(self, *, feed_only: bool = False) -> list[WorkTypeResponse]:
        statement = (
            select(WorkTypeModel, WorkTypeGroupModel)
            .join(WorkTypeGroupModel, WorkTypeGroupModel.group_id == WorkTypeModel.group_id)
            .where(WorkTypeModel.is_active.is_(True), WorkTypeModel.code.not_in(RETIRED_WORK_TYPE_CODES))
            .order_by(WorkTypeGroupModel.position, WorkTypeGroupModel.group_id,
                      WorkTypeModel.position, WorkTypeModel.name_en, WorkTypeModel.type_id)
        )
        if feed_only:
            # Check the whole public feed, independent of pagination, search and personalization.
            statement = statement.where(text("""
                exists (
                    select 1
                    from inkfig_internal.visible_works w
                    join user_accounts a on a.user_id = w.owner_user_id
                    where w.status = 'published' and a.account_status = 'active'
                      and (w.type_id = work_types.type_id or w.secondary_type_id = work_types.type_id)
                )
            """))
        rows = await self._session.execute(statement)
        return [self._type_response(category, group) for category, group in rows]

    async def create_type(self, data: CreateWorkTypeRequest) -> WorkTypeResponse:
        group = await self._lock_type_group(data.group_id)
        type_id = uuid4()
        category = WorkTypeModel(
            type_id=type_id, code=str(type_id), name_en=data.name_en, name_ar=data.name_ar,
            is_active=True, group_id=group.group_id, position=await self._next_type_position(group.group_id),
            direct_selection=False,
        )
        self._session.add(category)
        response = self._type_response(category, group)
        await self._session.commit()
        return response

    async def update_type(self, type_id: UUID, data: UpdateWorkTypeRequest, can_move: bool) -> WorkTypeResponse | None:
        category = await self._session.scalar(
            select(WorkTypeModel).where(
                WorkTypeModel.type_id == type_id,
                WorkTypeModel.is_active.is_(True),
                WorkTypeModel.code.not_in(RETIRED_WORK_TYPE_CODES),
            ).with_for_update()
        )
        if category is None:
            return None
        moving = category.group_id != data.group_id
        if moving and not can_move:
            raise WorkTypeGroupPermissionError
        group = await self._lock_type_group(data.group_id)
        if moving:
            category.position = await self._next_type_position(group.group_id)
            category.group_id = group.group_id
        category.name_en = data.name_en
        category.name_ar = data.name_ar
        response = self._type_response(category, group)
        await self._session.commit()
        return response

    async def list_type_groups(self) -> list[WorkTypeGroupResponse]:
        groups = await self._session.scalars(
            select(WorkTypeGroupModel).order_by(WorkTypeGroupModel.position, WorkTypeGroupModel.group_id)
        )
        return [WorkTypeGroupResponse.model_validate(group, from_attributes=True) for group in groups]

    async def save_type_group(self, group_id: UUID | None, data: SaveWorkTypeGroupRequest) -> WorkTypeGroupResponse:
        if group_id is None:
            group = WorkTypeGroupModel(group_id=uuid4(), **data.model_dump())
            self._session.add(group)
        else:
            group = await self._lock_type_group(group_id)
            group.name_en = data.name_en
            group.name_ar = data.name_ar
            group.position = data.position
        response = WorkTypeGroupResponse.model_validate(group, from_attributes=True)
        await self._session.commit()
        return response

    async def delete_type_group(self, group_id: UUID) -> None:
        group = await self._lock_type_group(group_id)
        has_categories = await self._session.scalar(
            select(select(WorkTypeModel.type_id).where(WorkTypeModel.group_id == group_id).exists())
        )
        if has_categories:
            raise WorkTypeGroupNotEmptyError
        await self._session.delete(group)
        await self._session.commit()

    async def _lock_type_group(self, group_id: UUID) -> WorkTypeGroupModel:
        group = await self._session.scalar(
            select(WorkTypeGroupModel).where(WorkTypeGroupModel.group_id == group_id).with_for_update()
        )
        if group is None:
            raise WorkTypeGroupNotFoundError
        return group

    async def _next_type_position(self, group_id: UUID) -> int:
        return await self._session.scalar(
            select(func.coalesce(func.max(WorkTypeModel.position), 0) + 1)
            .where(WorkTypeModel.group_id == group_id)
        ) or 1

    @staticmethod
    def _type_response(category: WorkTypeModel, group: WorkTypeGroupModel) -> WorkTypeResponse:
        return WorkTypeResponse(
            type_id=category.type_id, code=category.code, name_en=category.name_en, name_ar=category.name_ar,
            group=WorkTypeGroupResponse.model_validate(group, from_attributes=True),
            position=category.position, direct_selection=category.direct_selection,
        )

    async def delete_type(self, type_id: UUID) -> bool:
        removed = await self._session.scalar(
            update(WorkTypeModel).where(WorkTypeModel.type_id == type_id)
            .values(is_active=False).returning(WorkTypeModel.type_id)
        )
        await self._session.commit()
        return removed is not None

    async def _validate_categories(self, primary: UUID, secondary: UUID | None,
                                   retained: tuple[UUID, UUID | None] | None = None) -> None:
        ids = [item for item in (primary, secondary) if item is not None and (retained is None or item not in retained)]
        if not ids:
            return
        active = select(WorkTypeModel.type_id).where(
            WorkTypeModel.type_id.in_(ids),
            WorkTypeModel.is_active.is_(True),
            WorkTypeModel.code.not_in(RETIRED_WORK_TYPE_CODES),
        ).order_by(WorkTypeModel.type_id).with_for_update(read=True).subquery()
        count = await self._session.scalar(select(func.count()).select_from(active))
        if count != len(ids):
            raise WorkTypeNotFoundError

    async def _require_public_publishing(self, owner: UUID) -> None:
        # Read current restrictions, including for drafts started before a block.
        allowed = await self._session.scalar(text("""
            SELECT NOT publishing_blocked OR inkfig_internal.block_until(user_id,'publishing')<=statement_timestamp()
            FROM user_accounts
            WHERE user_id=:owner AND is_active AND account_status='active'
              AND email_verified_at IS NOT NULL FOR SHARE
        """), {"owner": owner})
        if not allowed:
            raise ExhibitionError(403, "Public publishing is blocked for this account.")

    async def create_draft(
        self,
        work_id: UUID,
        owner_id: UUID,
        data: CreateWorkUploadRequest,
        bucket: str,
        path: str,
    ) -> bool:
        if data.exhibition_id is None:
            await self._require_public_publishing(owner_id)
        await self._validate_categories(data.type_id, data.secondary_type_id)
        values = dict(
            work_id=work_id,
            owner_user_id=owner_id,
            type_id=data.type_id,
            secondary_type_id=data.secondary_type_id,
            title=data.title.strip(),
            description=data.description.strip(),
            storage_bucket=bucket,
            storage_path=path,
            mime_type=data.mime_type,
            file_size=data.file_size,
            status="draft",
            upload_exhibition_id=data.exhibition_id,
            resubmission_source_id=data.resubmitted_from_id,
            photo_upload_key=data.photo_upload_key,
        )
        if data.video_upload_key is not None:
            inserted = await self._session.scalar(
                insert(WorkModel).values(**values).on_conflict_do_nothing(
                    index_elements=[WorkModel.work_id],
                ).returning(WorkModel.work_id)
            )
            if inserted is None:
                await self._session.rollback()
                return False
        if data.photo_upload_key is not None:
            inserted = await self._session.scalar(
                insert(WorkModel).values(**values).on_conflict_do_nothing(
                    index_elements=[WorkModel.owner_user_id, WorkModel.photo_upload_key],
                    index_where=WorkModel.photo_upload_key.is_not(None),
                ).returning(WorkModel.work_id)
            )
            if inserted is None:
                await self._session.rollback()
                return False
        if data.exhibition_id is not None:
            await self._exhibitions.validate_upload(data.exhibition_id, owner_id)
            if data.resubmitted_from_id:
                await self._exhibitions.require_rejected(data.exhibition_id, owner_id, data.resubmitted_from_id)
        if data.photo_upload_key is None and data.video_upload_key is None:
            self._session.add(WorkModel(**values))
            await self._session.flush()
        self._session.add_all(
            WorkLinkModel(
                work_id=work_id,
                url=str(link.url),
                label=link.label.strip() if link.label else None,
                position=position,
            )
            for position, link in enumerate(data.links)
        )
        await self._session.commit()
        return True

    async def find_photo_upload(self, owner_id: UUID, key: UUID) -> UUID | None:
        async with self._session.begin():
            return await self._session.scalar(select(WorkModel.work_id).where(
                WorkModel.owner_user_id == owner_id, WorkModel.photo_upload_key == key,
            ))

    async def publish(self, work_id: UUID, owner_id: UUID) -> bool:
        model = await self._lock_upload(work_id, owner_id)
        if model is None:
            return False
        exhibition_id = model.upload_exhibition_id
        if model.status == "published":
            return exhibition_id is not None
        if exhibition_id is not None:
            await self._exhibitions.stage_upload_submission(exhibition_id, owner_id, work_id)
        model.status, model.published_at = "published", datetime.now(UTC)
        await self._session.commit()
        if exhibition_id is not None:
            await publish_exhibition_updates(self._session, exhibition_id, owner_id)
        return True

    async def claim_video(self, work_id: UUID, owner_id: UUID) -> UUID | None:
        token = uuid4()
        async with self._session.begin():
            work = await self._lock_upload(work_id, owner_id)
            if work is None or work.status != "draft" or work.mime_type not in VIDEO_EXTENSIONS:
                return None
            if await self._session.scalar(text("""
                SELECT EXISTS (SELECT 1 FROM public.work_content_reviews
                               WHERE work_id=:id AND scope='public' AND status='pending')
            """), {"id": work_id}):
                return None
            return await self._session.scalar(text("""
                INSERT INTO public.video_publication_claims AS claim (work_id, token, expires_at)
                VALUES (:id, :token, clock_timestamp() + interval '120 seconds')
                ON CONFLICT (work_id) DO UPDATE
                SET token = excluded.token, expires_at = excluded.expires_at
                WHERE claim.expires_at <= clock_timestamp()
                RETURNING token
            """), {"id": work_id, "token": token})

    async def release_video(self, work_id: UUID, token: UUID) -> None:
        async with self._session.begin():
            await self._session.execute(text("""
                UPDATE public.video_publication_claims SET expires_at = clock_timestamp()
                WHERE work_id = :id AND token = :token
            """), {"id": work_id, "token": token})

    async def video_checkpoint(self, work_id: UUID, token: UUID, digest: str, model: str) -> list[float] | None:
        async with self._session.begin():
            vector = await self._session.scalar(text("""
                SELECT embedding FROM public.video_publication_claims
                WHERE work_id = :id AND token = :token AND expires_at > clock_timestamp()
                  AND source_sha256 = :digest AND model_name = :model
            """), {"id": work_id, "token": token, "digest": digest, "model": model})
            return [float(value) for value in vector] if isinstance(vector, list) else None

    async def checkpoint_video(
        self, work_id: UUID, token: UUID, digest: str, model: str, embedding: list[float],
    ) -> bool:
        async with self._session.begin():
            return await self._session.scalar(text("""
                UPDATE public.video_publication_claims
                SET source_sha256 = :digest, model_name = :model, embedding = CAST(:embedding AS jsonb)
                WHERE work_id = :id AND token = :token AND expires_at > clock_timestamp()
                RETURNING token
            """), {"id": work_id, "token": token, "digest": digest, "model": model,
                   "embedding": json.dumps(embedding)}) is not None

    async def video_screening_checkpoint(
        self, work_id: UUID, token: UUID, digest: str, model: str,
    ) -> VideoScreeningCheckpoint | None:
        async with self._session.begin():
            row = (await self._session.execute(text("""
                SELECT embedding, moderation_result FROM public.video_publication_claims
                WHERE work_id=:id AND token=:token AND expires_at > clock_timestamp()
                  AND source_sha256=:digest AND model_name=:model AND moderation_result IS NOT NULL
            """), {"id": work_id, "token": token, "digest": digest, "model": model})).mappings().first()
        if row is None or row.moderation_result.get("policy") != VIDEO_SCREENING_POLICY:
            return None
        value = row.moderation_result["match"]
        match = VideoReviewMatch(**value) if value is not None else None
        return VideoScreeningCheckpoint([float(component) for component in row.embedding], match,
                                        row.moderation_result.get("duration_ms"))

    async def save_video_screening(
        self, work_id: UUID, token: UUID, digest: str, model: str,
        checkpoint: VideoScreeningCheckpoint, frames: list[VideoFrameEmbedding],
    ) -> bool:
        match = checkpoint.match
        summary = {
            "policy": VIDEO_SCREENING_POLICY,
            "duration_ms": checkpoint.duration_ms,
            "match": None if match is None else {
                "timestamp_ms": match.timestamp_ms,
                "similarity": match.similarity,
                "caption_key": match.caption_key,
            },
        }
        async with self._session.begin():
            locked = await self._session.scalar(text("""
                SELECT work_id FROM public.works WHERE work_id=:id FOR UPDATE
            """), {"id": work_id})
            if locked is None:
                return False
            saved = await self._session.scalar(text("""
                UPDATE public.video_publication_claims SET source_sha256=:digest, model_name=:model,
                      embedding=cast(:embedding as jsonb), moderation_result=cast(:summary as jsonb)
                WHERE work_id=:id AND token=:token AND expires_at > clock_timestamp()
                RETURNING work_id
            """), {"id": work_id, "token": token, "digest": digest, "model": model,
                   "embedding": json.dumps(checkpoint.clip_embedding), "summary": json.dumps(summary)})
            if saved is None:
                return False
            await self._session.execute(text("DELETE FROM public.work_video_frame_embeddings WHERE work_id=:id"), {"id": work_id})
            await self._session.execute(text("""
                INSERT INTO public.work_video_frame_embeddings(work_id, timestamp_ms, model_name, embedding)
                VALUES (:id, :timestamp, :model, cast(:embedding as extensions.vector))
            """), [{"id": work_id, "timestamp": frame.timestamp_ms, "model": model,
                    "embedding": self._vector_literal(frame.embedding)} for frame in frames])
        return True

    async def _record_video_match(self, work: WorkModel, scope: str, match: VideoReviewMatch) -> None:
        await self._session.execute(text("""
            INSERT INTO public.work_content_reviews(work_id, owner_user_id, title, scope,
                                                   flagged_captions, video_timestamp_ms)
            VALUES (:id, :owner, :title, :scope, cast(:flags as jsonb), :timestamp)
            ON CONFLICT (work_id) DO NOTHING
        """), {"id": work.work_id, "owner": work.owner_user_id, "title": work.title,
               "scope": scope, "flags": json.dumps({match.caption_key: match.similarity}),
               "timestamp": match.timestamp_ms})

    async def _owns_video_claim(self, work_id: UUID, token: UUID) -> bool:
        return await self._session.scalar(text("""
            SELECT token FROM public.video_publication_claims WHERE work_id=:id AND token=:token
            AND expires_at > clock_timestamp() FOR UPDATE
        """), {"id": work_id, "token": token}) is not None

    async def hold_screened_video(
        self, work_id: UUID, owner_id: UUID, token: UUID, model: str,
        checkpoint: VideoScreeningCheckpoint, bucket: str, duration_ms: int,
    ) -> bool:
        match = checkpoint.match
        if match is None:
            return False
        async with self._session.begin():
            work = await self._lock_upload(work_id, owner_id)
            if work is None or work.status != "draft" or work.upload_exhibition_id is not None:
                return False
            if not await self._owns_video_claim(work_id, token):
                return False
            work.storage_bucket = bucket
            work.video_duration_ms = duration_ms
            await self._record_video_match(work, "public", match)
            await self._write_embedding(work_id, checkpoint.clip_embedding, model)
            await self._session.execute(text("DELETE FROM public.video_publication_claims WHERE work_id=:id"),
                                        {"id": work_id})
        return True

    async def publish_video(
        self, work_id: UUID, owner_id: UUID, media: ImageMedia,
        embedding: list[float], model_name: str, token: UUID, duration_ms: int,
        review_match: VideoReviewMatch | None = None,
    ) -> bool:
        async with self._session.begin():
            model = await self._lock_upload(work_id, owner_id)
            if model is None or model.mime_type not in VIDEO_EXTENSIONS:
                return False
            if model.status == "published":
                return True
            if not await self._owns_video_claim(work_id, token):
                return False
            exhibition_id = model.upload_exhibition_id
            if exhibition_id is not None:
                # The upload draft already records the permanent bucket for its selected mode.
                submission = await self._exhibitions.stage_upload_submission(exhibition_id, owner_id, work_id)
                if review_match is not None:
                    await self._record_video_match(model, "exhibition", review_match)
            model.video_duration_ms = duration_ms
            model.media = media.model_dump(mode="json")
            model.status, model.published_at = "published", datetime.now(UTC)
            await self._session.flush()
            await self._write_embedding(work_id, embedding, model_name)
            tags = SqlAlchemyWorkTagRepository(self._session)
            if not await timed("video.tags", tags.classify_in_transaction(work_id, model_name)):
                raise WorkVideoIndexUnavailableError
            await self._session.execute(text(
                "DELETE FROM public.video_publication_claims WHERE work_id = :id AND token = :token"
            ), {"id": work_id, "token": token})
        if exhibition_id is not None:
            await notify_media_change(submission=submission)
            await publish_exhibition_updates(self._session, exhibition_id, owner_id)
        return True

    async def _lock_upload(self, work_id: UUID, owner_id: UUID, *, rejecting: bool = False) -> WorkModel | None:
        work = await self._session.scalar(
            select(WorkModel).where(
                WorkModel.work_id == work_id,
                WorkModel.owner_user_id == owner_id,
                WorkModel.status.in_(["draft", "published"]),
            ).with_for_update()
        )

        if work is not None and work.status == "draft" and work.upload_exhibition_id is None and not rejecting:
            await self._require_public_publishing(owner_id)
        return work

    async def upload_state(self, work_id: UUID, owner_id: UUID) -> WorkUploadState | None:
        async with self._session.begin():
            row = (await self._session.execute(
                select(WorkModel.storage_path, WorkModel.status, WorkModel.upload_exhibition_id, WorkModel.resubmission_source_id,
                       WorkModel.photo_upload_key, WorkModel.file_size, WorkModel.storage_bucket, WorkModel.mime_type).where(
                    WorkModel.work_id == work_id,
                    WorkModel.owner_user_id == owner_id,
                    or_(WorkModel.status == "draft", and_(
                        WorkModel.status == "published", or_(
                            WorkModel.upload_exhibition_id.is_not(None),
                            WorkModel.photo_upload_key.is_not(None),
                            WorkModel.mime_type.in_(VIDEO_EXTENSIONS),
                        ),
                    )),
                )
            )).one_or_none()
            if row is None:
                return None
            compare_path = None
            if row.status == "draft" and row.upload_exhibition_id is None:
                await self._require_public_publishing(owner_id)
            if row.status == "draft" and row.upload_exhibition_id is not None:
                await self._exhibitions.validate_upload(row.upload_exhibition_id, owner_id)
                if row.resubmission_source_id:
                    parent = await self._exhibitions.require_rejected(row.upload_exhibition_id, owner_id, row.resubmission_source_id)
                    if not parent.get("media_removed") and not await self._exhibitions.metadata_changed(parent["work_id"], work_id):
                        compare_path = parent["storage_path"]
            pending = await self._session.scalar(text("""
                SELECT EXISTS (SELECT 1 FROM public.work_content_reviews
                               WHERE work_id=:id AND scope='public' AND status='pending')
            """), {"id": work_id}) if row.status == "draft" else False
            return WorkUploadState(row.storage_path, row.status == "published",
                                   row.photo_upload_key is not None, row.file_size, row.storage_bucket,
                                   row.upload_exhibition_id, bool(pending), row.mime_type, compare_path,
                                   row.resubmission_source_id)

    async def claim_photo(self, work_id: UUID, stage: Literal["publish", "index"]) -> UUID | None:
        token = uuid4()
        status = "draft" if stage == "publish" else "published"
        async with self._session.begin():
            work = await self._session.scalar(text("""
                SELECT work_id FROM public.works
                WHERE work_id = :id AND status = :status
                  AND (:stage = 'publish' OR (photo_upload_key IS NOT NULL AND tags_scored_at IS NULL))
                  AND NOT EXISTS (SELECT 1 FROM public.work_content_reviews r
                                  WHERE r.work_id=:id AND r.scope='public' AND r.status='pending')
                FOR UPDATE
            """), {"id": work_id, "stage": stage, "status": status})
            if work is None:
                return None
            return await self._session.scalar(text("""
                INSERT INTO public.photo_processing_claims AS claim (work_id, stage, token, expires_at)
                VALUES (:id, :stage, :token, clock_timestamp() + interval '120 seconds')
                ON CONFLICT (work_id, stage) DO UPDATE
                SET token = excluded.token, expires_at = excluded.expires_at
                WHERE claim.expires_at <= clock_timestamp()
                RETURNING token
            """), {"id": work_id, "stage": stage, "token": token, "status": status})

    async def release_photo(
        self, work_id: UUID, stage: Literal["publish", "index"], token: UUID,
    ) -> None:
        async with self._session.begin():
            await self._session.execute(text("""
                DELETE FROM public.photo_processing_claims
                WHERE work_id = :id AND stage = :stage AND token = :token
            """), {"id": work_id, "stage": stage, "token": token})

    async def _owns_photo_claim(
        self, work_id: UUID, stage: Literal["publish", "index"], token: UUID,
    ) -> bool:
        return await self._session.scalar(text("""
            SELECT token FROM public.photo_processing_claims
            WHERE work_id = :id AND stage = :stage AND token = :token
              AND expires_at > clock_timestamp()
            FOR UPDATE
        """), {"id": work_id, "stage": stage, "token": token}) is not None

    async def finish_photo_publication(
        self, work_id: UUID, owner_id: UUID, token: UUID, media: ImageMedia | None,
    ) -> bool:
        async with self._session.begin():
            model = await self._lock_upload(work_id, owner_id)
            if model is None or model.status != "draft" or model.photo_upload_key is None:
                return False
            if not await self._owns_photo_claim(work_id, "publish", token):
                return False
            exhibition_id = model.upload_exhibition_id
            if exhibition_id is not None:
                await self._exhibitions.stage_upload_submission(exhibition_id, owner_id, work_id)
            if media is not None:
                model.media = media.model_dump(mode="json")
            model.status, model.published_at = "published", datetime.now(UTC)
        if exhibition_id is not None:
            await publish_exhibition_updates(self._session, exhibition_id, owner_id)
            # The broadcaster can leave a read transaction open.
            await self._session.rollback()
        return True

    async def finish_screened_photo(
        self, work_id: UUID, owner_id: UUID, token: UUID, media: ImageMedia | None, bucket: str,
        embedding: list[float], model_name: str, flags: dict[str, float],
    ) -> Literal["published", "pending_review"] | None:
        async with self._session.begin():
            work = await self._lock_upload(work_id, owner_id)
            if work is None or work.status != "draft" or not await self._owns_photo_claim(work_id, "publish", token):
                return None
            exhibition_id = work.upload_exhibition_id
            if flags:
                await self._session.execute(text("""
                    INSERT INTO public.work_content_reviews(work_id, owner_user_id, title, scope, flagged_captions)
                    VALUES (:id, :owner, :title, :scope, cast(:flags as jsonb))
                    ON CONFLICT (work_id) DO NOTHING
                """), {"id": work_id, "owner": owner_id, "title": work.title,
                       "scope": "exhibition" if exhibition_id else "public", "flags": json.dumps(flags)})
            work.storage_bucket = bucket
            await self._write_embedding(work_id, embedding, model_name)
            if flags and exhibition_id is None:
                return "pending_review"
            if exhibition_id is not None:
                await self._exhibitions.stage_upload_submission(exhibition_id, owner_id, work_id)
            if media is not None:
                work.media = media.model_dump(mode="json")
            work.status, work.published_at = "published", datetime.now(UTC)
            await self._session.flush()
            await timed("photo.tags", SqlAlchemyWorkTagRepository(self._session).classify_in_transaction(work_id, model_name))
        if exhibition_id is not None:
            await publish_exhibition_updates(self._session, exhibition_id, owner_id)
            await self._session.rollback()
        return "published"

    async def pending_review_path(self, work_id: UUID) -> str | None:
        # Match the review queue and decision scope. Do not accept storage keys from clients.
        async with self._session.begin():
            row = (await self._session.execute(text("""
                SELECT w.storage_path, w.storage_bucket
                FROM public.work_content_reviews r
                JOIN public.works w ON w.work_id=r.work_id AND w.owner_user_id=r.owner_user_id
                WHERE r.work_id=:id AND r.scope='public' AND r.status='pending'
                  AND w.status='draft' AND w.upload_exhibition_id IS NULL
            """), {"id": work_id})).mappings().first()
        if not row:
            return None
        path: str = row.storage_path
        expected = R2_STAGING_BUCKET if path.startswith(R2_VIDEO_PREFIX) else CONTENT_REVIEW_BUCKET
        return path if row.storage_bucket == expected else None

    async def count_content_reviews(self) -> ContentReviewCounts:
        async with self._session.begin():
            result = await self._session.execute(text("""
                SELECT count(*) FILTER (WHERE r.status='pending') AS pending_count,
                       count(*) FILTER (WHERE r.status='approved' AND EXISTS (
                           SELECT 1 FROM inkfig_internal.regular_work_ids ids WHERE ids.work_id=r.work_id
                       )) AS approved_count,
                       count(*) FILTER (WHERE r.status='rejected') AS rejected_count
                FROM public.work_content_reviews r
                WHERE r.scope='public'
            """))
            return ContentReviewCounts.model_validate(result.mappings().one())

    async def list_content_review(
        self, status: ContentReviewStatus, limit: int, cursor: int,
    ) -> list[tuple[ContentReviewItem, str | None]]:
        async with self._session.begin():
            rows = (await self._session.execute(text("""
                SELECT r.work_id, r.owner_user_id, r.title, r.status, r.created_at, r.video_timestamp_ms,
                       r.reviewed_at, reviewer.full_name AS reviewer_name,
                       coalesce(p.full_name, 'InkFig artist') artist_name,
                       p.avatar_object_path AS artist_avatar_path,
                       w.storage_path, w.storage_bucket, w.mime_type, w.video_duration_ms,
                       CASE WHEN r.status='approved' AND w.status='published'
                                 AND EXISTS (SELECT 1 FROM inkfig_internal.regular_work_ids ids WHERE ids.work_id=w.work_id)
                            THEN w.media->'sizes' END AS preview_sizes
                FROM public.work_content_reviews r
                LEFT JOIN public.works w ON w.work_id=r.work_id
                LEFT JOIN public.user_profiles p ON p.user_id=r.owner_user_id
                LEFT JOIN public.user_profiles reviewer ON reviewer.user_id=r.reviewer_id
                WHERE r.scope='public' AND r.status=:status
                  AND (r.status <> 'approved' OR EXISTS (SELECT 1 FROM inkfig_internal.regular_work_ids ids WHERE ids.work_id=w.work_id))
                ORDER BY CASE WHEN r.status = 'pending' THEN r.created_at ELSE r.reviewed_at END DESC NULLS LAST,
                         r.work_id
                LIMIT :limit OFFSET :cursor
            """), {"status": status, "limit": limit, "cursor": cursor})).mappings().all()
        return [(ContentReviewItem(
            work_id=row.work_id, owner_user_id=row.owner_user_id,
            title=row.title, artist_name=row.artist_name,
            artist_avatar_url=self._storage.profile_avatar_url(row.artist_avatar_path),
            status=row.status, created_at=row.created_at,
            reviewed_at=row.get("reviewed_at"), reviewer_name=row.get("reviewer_name"),
            preview_sizes=row.preview_sizes or None,
            image_url=self._storage.work_image_url(row.storage_path)
                if row.storage_path and status == "approved" else None,
            video_duration_ms=row.get("video_duration_ms"),
            video_url=self._storage.work_video_url(row.storage_path)
                if row.storage_path and status == "approved" else None,
            is_video=row.video_timestamp_ms is not None or row.mime_type in VIDEO_EXTENSIONS,
            video_timestamp_ms=row.video_timestamp_ms if status == "pending" else None,
        ), row.storage_path if row.storage_bucket in (CONTENT_REVIEW_BUCKET, R2_STAGING_BUCKET)
             and status == "pending" else None)
            for row in rows]

    async def decide_content_review(
        self, work_id: UUID, actor: UUID, decision: Literal["approved", "rejected"], public_bucket: str,
        apply_media: Callable[[str, str], Awaitable[ImageMedia | None]],
    ) -> bool:
        async with self._session.begin():
            row = (await self._session.execute(text("""
                SELECT owner_user_id, title, status FROM public.work_content_reviews
                WHERE work_id=:id AND scope='public' FOR UPDATE
            """), {"id": work_id})).mappings().first()
            if row is None:
                return False
            if row.status != "pending":
                return bool(row.status == decision)
            work = await self._lock_upload(work_id, row.owner_user_id, rejecting=decision == "rejected")
            if work is None or work.status != "draft" or work.storage_bucket not in (CONTENT_REVIEW_BUCKET, R2_STAGING_BUCKET):
                return False
            media = await apply_media(work.storage_path, work.mime_type)
            if decision == "approved":
                if media is not None:
                    work.media = media.model_dump(mode="json")
                work.storage_bucket = R2_PUBLISHED_BUCKET if work.storage_path.startswith(R2_VIDEO_PREFIX) else public_bucket
                work.status, work.published_at = "published", datetime.now(UTC)
                await self._session.flush()
                model_name = await self._session.scalar(text(
                    "SELECT model_name FROM public.work_embeddings WHERE work_id=:id"
                ), {"id": work_id})
                if model_name:
                    await SqlAlchemyWorkTagRepository(self._session).classify_in_transaction(work_id, model_name)
            else:
                await self._session.delete(work)
                await self._session.execute(text("""
                    INSERT INTO public.notifications(recipient_user_id, actor_user_id, event_type,
                                                      work_title_snapshot, decision_reason, decision_key)
                    VALUES (:owner, :actor, 'work_deleted', :title, :reason, :key)
                """), {"owner": row.owner_user_id, "actor": actor, "title": row.title,
                       "reason": CONTENT_REJECTION_REASON, "key": f"content_review:{work_id}"})
            await self._session.execute(text("""
                UPDATE public.work_content_reviews SET status=:status, reviewer_id=:actor, reviewed_at=now()
                WHERE work_id=:id
            """), {"status": decision, "actor": actor, "id": work_id})
        if decision == "rejected":
            try:
                await publish_notifications_changed(self._session, row.owner_user_id)
            except Exception:
                logger.exception("Live photo content review notification delivery failed")
            finally:
                await self._session.rollback()
        return True

    async def photo_index_has_embedding(self, work_id: UUID) -> bool:
        async with self._session.begin():
            return await self._session.scalar(text("""
                SELECT work_id FROM public.work_embeddings WHERE work_id = :id
            """), {"id": work_id}) is not None

    async def save_claimed_photo_embedding(
        self, work_id: UUID, token: UUID, embedding: list[float], model: str,
    ) -> bool:
        async with self._session.begin():
            await self._session.execute(text(
                "SELECT work_id FROM public.works WHERE work_id = :id FOR UPDATE"
            ), {"id": work_id})
            if not await self._owns_photo_claim(work_id, "index", token):
                return False
            await self._write_embedding(work_id, embedding, model)
        return True

    async def tag_claimed_photo(self, work_id: UUID, token: UUID, model: str) -> bool:
        async with self._session.begin():
            # Use the same lock order as work deletion and photo publication.
            await self._session.execute(text(
                "SELECT work_id FROM public.works WHERE work_id = :id FOR UPDATE"
            ), {"id": work_id})
            if await self._owns_photo_claim(work_id, "index", token):
                return await SqlAlchemyWorkTagRepository(self._session).classify_in_transaction(work_id, model)
            return False

    async def pending_photo_indexes(self, limit: int) -> list[tuple[UUID, str]]:
        async with self._session.begin():
            rows = (await self._session.execute(text("""
                SELECT w.work_id, w.storage_path
                FROM public.works w
                JOIN public.user_accounts a ON a.user_id = w.owner_user_id
                WHERE w.status = 'published' AND w.photo_upload_key IS NOT NULL
                  AND EXISTS (SELECT 1 FROM inkfig_internal.regular_work_ids ids WHERE ids.work_id=w.work_id)
                  AND w.tags_scored_at IS NULL AND a.account_status = 'active'
                  AND NOT EXISTS (
                    SELECT 1 FROM public.photo_processing_claims c
                    WHERE c.work_id = w.work_id AND c.stage = 'index'
                      AND c.expires_at > clock_timestamp()
                  )
                ORDER BY w.published_at, w.work_id
                LIMIT :limit
            """), {"limit": limit})).all()
        return [(row.work_id, row.storage_path) for row in rows]

    async def list_gallery_wall(self, limit: int) -> list[GalleryWallWork]:
        # Rank public photos using active likes, then return only small delivery variants.
        stmt = text(f"""
            with candidates as materialized (
                select w.work_id, w.owner_user_id, w.title, w.media, w.storage_path, w.created_at,
                       {public_media_sql("w.work_id")} as delivery_prefix
                from inkfig_internal.visible_works w
                join public.user_accounts a on a.user_id=w.owner_user_id and a.account_status='active'
                where w.mime_type like 'image/%'
                  and jsonb_path_exists(w.media, '$ ? (@.width > 0 && @.height > 0)')
            ), ranked as (
                select c.*,
                       (select count(*) from public.work_likes l
                        join public.user_accounts a on a.user_id=l.user_id and a.account_status='active'
                        where l.work_id=c.work_id) as like_count
                from candidates c
                where (c.delivery_prefix='__regular__' and jsonb_path_exists(c.media,
                    '$.sizes[*] ? (@.w > 0 && @.w <= 640 && @.url.type() == "string" && @.url != "")'))
                   or (:watermarks_available and c.delivery_prefix like '%/previews')
                order by like_count desc, c.created_at desc, c.work_id desc
                limit :limit
            )
            select ranked.*, coalesce(p.full_name, 'InkFig artist') as artist_name
            from ranked left join public.user_profiles p on p.user_id=ranked.owner_user_id
            order by ranked.like_count desc, ranked.created_at desc, ranked.work_id desc
        """)
        rows = (await self._session.execute(stmt, {
            "limit": limit, "watermarks_available": isinstance(self._storage, R2VideoWorkStorage),
        })).mappings()
        works: list[GalleryWallWork] = []
        for row in rows:
            media = delivery_media(self._storage, row["storage_path"], row["delivery_prefix"], row["media"])["media"]
            if not media:
                continue
            sizes = sorted(
                (size for size in media["sizes"] if 0 < size["w"] <= 640 and size["url"]),
                key=lambda size: size["w"],
            )
            if sizes:
                works.append(GalleryWallWork.model_validate({
                    **row, "width": media["width"], "height": media["height"], "sizes": sizes,
                }))
        return works

    async def list_published(
        self,
        viewer_id: UUID | None,
        limit: int,
        before: datetime | None,
        type_code: str | None,
        owner_id: UUID | None = None,
        liked_by_id: UUID | None = None,
        saved_by_id: UUID | None = None,
        work_id: UUID | None = None,
        exhibition_id: UUID | None = None,
        *,
        submission_id: UUID | None = None,
        submission_owner: UUID | None = None,
    ) -> list[WorkResponse]:
        profile_joins: list[str] = []
        filters = ["w.status = 'published'"]
        parameters: dict[str, object] = {"viewer": viewer_id, "limit": limit}

        if submission_id is not None:
            # Older approved withdrawals removed the link. Only a recorded
            # participant or an authorized reviewer can use this private path.
            profile_joins.append("""join (
                select submission_id, exhibition_id, work_id, user_id from exhibition_submissions
                where submission_id=:submission_id
                union all
                select h.submission_id,h.exhibition_id,h.work_id,h.participant_id
                from exhibition_submission_history h
                where h.submission_id=:submission_id and h.action='withdrawal_approved'
                  and not exists(select 1 from exhibition_submissions x where x.submission_id=h.submission_id)
            ) s on s.work_id = w.work_id""")
            filters.extend(["s.exhibition_id = :exhibition_id", "s.submission_id = :submission_id"])
            parameters.update(exhibition_id=exhibition_id, submission_id=submission_id)
            if submission_owner is not None:
                filters.append("s.user_id = :submission_owner")
                parameters["submission_owner"] = submission_owner
        else:
            filters.append("exists(select 1 from inkfig_internal.visible_works v where v.work_id = w.work_id)")

        if type_code is not None:
            filters.append(work_category_filter(type_code, parameters))
        if before is not None:
            filters.append("w.created_at < :before")
            parameters["before"] = before
        if owner_id is not None:
            filters.append("w.owner_user_id = :owner_id")
            parameters["owner_id"] = owner_id
        if work_id is not None:
            filters.append("w.work_id = :work_id")
            parameters["work_id"] = work_id
        if liked_by_id is not None:
            profile_joins.append(
                "join work_likes profile_like "
                "on profile_like.work_id = w.work_id "
                "and profile_like.user_id = :liked_by_id"
            )
            parameters["liked_by_id"] = liked_by_id
        if saved_by_id is not None:
            profile_joins.append(
                "join work_saves profile_save "
                "on profile_save.work_id = w.work_id "
                "and profile_save.user_id = :saved_by_id"
            )
            parameters["saved_by_id"] = saved_by_id

        watermark = public_media_sql("w.work_id")
        if exhibition_id is not None:
            contextual = exhibition_media_sql("w.work_id", "cast(:exhibition_id as uuid)")
            watermark = contextual
            parameters["exhibition_id"] = exhibition_id

        # Only trusted, fixed fragments are interpolated. Optional predicates are
        # omitted instead of expressed as ``parameter is null OR ...`` so Postgres
        # can choose the matching partial/composite index for each feed variant.
        stmt = text(
            f"""
            select
                w.work_id,
                {work_rating_sql("w.work_id")} as exhibition_rating,
                {"exists(select 1 from inkfig_internal.regular_work_ids ids where ids.work_id=w.work_id)" if work_id is not None else "null"} as regular_work,
                {work_exhibitions_sql("w.work_id") if work_id is not None or submission_id is not None else "'[]'::jsonb"} as exhibitions,
                {has_work_exhibition_sql("w.work_id")} as has_exhibition,
                {watermark} as watermark_prefix, w.storage_bucket,
                {"exists(select 1 from inkfig_internal.exhibition_media_deletions d where d.work_id=w.work_id)" if submission_id is not None else "false"} as media_removed,
                w.owner_user_id,
                coalesce(p.full_name, 'InkFig artist') as artist_name,
                p.avatar_object_path as artist_avatar_path,
                w.type_id,
                {SECONDARY_CATEGORY_FIELDS},
                t.name_en,
                t.name_ar,
                w.title,
                w.description,
                w.media,
                w.video_duration_ms,
                coalesce(
                    (select jsonb_agg(jsonb_build_object('url', wl.url, 'label', wl.label) order by wl.position)
                     from work_links wl where wl.work_id = w.work_id),
                    '[]'::jsonb
                ) as links,
                w.storage_path,
                w.mime_type,
                w.created_at,
                count(l.user_id) as like_count,
                coalesce(
                    bool_or(l.user_id = cast(:viewer as uuid)),
                    false
                ) as liked,
                exists (
                    select 1 from work_saves viewer_save
                    where viewer_save.work_id = w.work_id
                      and viewer_save.user_id = cast(:viewer as uuid)
                ) as saved
            from public.works w
            join work_types t on t.type_id = w.type_id
            left join work_types secondary_type on secondary_type.type_id = w.secondary_type_id
            join user_accounts owner_account on owner_account.user_id = w.owner_user_id and owner_account.account_status = 'active'
            {" ".join(profile_joins)}
            left join user_profiles p on p.user_id = w.owner_user_id
            left join work_likes l on l.work_id = w.work_id
              and exists (select 1 from user_accounts liker_account where liker_account.user_id = l.user_id and liker_account.account_status = 'active')
            where {" and ".join(filters)}
            group by w.work_id, p.full_name, p.avatar_object_path, t.type_id, secondary_type.type_id
            order by w.created_at desc, w.work_id desc
            limit :limit
            """
        )
        rows = list((await self._session.execute(stmt, parameters)).mappings())
        private = await private_submission_media(self._storage, rows) if submission_id is not None else {}
        return [
            WorkResponse(
                regular_work=r.get("regular_work"),
                exhibition_rating=r.get("exhibition_rating"),
                has_exhibition=r.get("has_exhibition", False),
                exhibitions=r.get("exhibitions", []),
                work_id=r.work_id,
                owner_user_id=r.owner_user_id,
                artist_name=r.artist_name,
                artist_avatar_url=self._storage.profile_avatar_url(r.artist_avatar_path),
                type_id=r.type_id,
                secondary_type_id=r.get("secondary_type_id"),
                secondary_type_name_en=r.get("secondary_type_name_en"),
                secondary_type_name_ar=r.get("secondary_type_name_ar"),
                type_name_en=r.name_en,
                type_name_ar=r.name_ar,
                title=r.title,
                description=r.description,
                links=r.links,
                **({"image_url": "", "video_url": None, "media": None} if r.get("media_removed") else
                   private.get(r.storage_path) or delivery_media(self._storage, r.storage_path, r.get("watermark_prefix"), r.media)),
                video_duration_ms=None if r.get("media_removed") else r.get("video_duration_ms"),
                mime_type=r.mime_type,
                like_count=r.like_count,
                liked_by_me=r.liked,
                saved_by_me=r.saved,
                created_at=r.created_at,
            )
            for r in rows
        ]

    async def set_like(self, work_id: UUID, user_id: UUID, liked: bool) -> bool:
        owner_id = await self._session.scalar(
            select(WorkModel.owner_user_id).where(
                WorkModel.work_id == work_id,
                text("exists(select 1 from inkfig_internal.visible_works v where v.work_id = works.work_id)"),
            )
        )
        if owner_id is None:
            return False
        if liked:
            self._session.add(WorkLikeModel(work_id=work_id, user_id=user_id))
            try:
                await self._session.commit()
            except IntegrityError:
                await self._session.rollback()
        else:
            await self._session.execute(
                delete(WorkLikeModel).where(
                    WorkLikeModel.work_id == work_id, WorkLikeModel.user_id == user_id
                )
            )
            await self._session.commit()
        if liked and owner_id != user_id:
            await self._record_notification(owner_id, user_id, "like", work_id)
        return True

    async def set_save(self, work_id: UUID, user_id: UUID, saved: bool) -> bool:
        owner_id = await self._session.scalar(
            select(WorkModel.owner_user_id).where(
                WorkModel.work_id == work_id,
                text("exists(select 1 from inkfig_internal.visible_works v where v.work_id = works.work_id)"),
            )
        )
        if owner_id is None:
            return False
        if saved:
            self._session.add(WorkSaveModel(work_id=work_id, user_id=user_id))
            try:
                await self._session.commit()
            except IntegrityError:
                await self._session.rollback()
        else:
            await self._session.execute(
                delete(WorkSaveModel).where(
                    WorkSaveModel.work_id == work_id, WorkSaveModel.user_id == user_id
                )
            )
            await self._session.commit()
        return True

    async def _record_notification(
        self, recipient_id: UUID, actor_id: UUID, event_type: str, work_id: UUID
    ) -> None:
        await self._session.execute(
            text(
                """
                insert into notifications(recipient_user_id, actor_user_id, event_type, work_id)
                values (:recipient_id, :actor_id, :event_type, :work_id)
                on conflict on constraint notifications_event_unique do update
                set created_at = now(), read_at = null
                """
            ),
            {
                "recipient_id": recipient_id,
                "actor_id": actor_id,
                "event_type": event_type,
                "work_id": work_id,
            },
        )
        await self._session.commit()
        await publish_notifications_changed(self._session, recipient_id)

    async def update_metadata(
        self, work_id: UUID, actor_id: UUID, data: UpdateWorkRequest, *, pending_submission_id: UUID | None = None
    ) -> bool:
        pending_exhibition = previous_work = None
        if pending_submission_id is not None:
            pending_exhibition, previous_work = await self._exhibitions.lock_pending_edit(
                pending_submission_id, work_id, actor_id
            )
        model = await self._session.scalar(
            select(WorkModel).where(
                WorkModel.work_id == work_id,
                WorkModel.status == "published",
            ).with_for_update()
        )
        if model is None:
            return False
        # Public membership flags omit unreleased, rejected and former submissions.
        exhibition_work = model.upload_exhibition_id is not None or await self._session.scalar(
            text("""
                select exists(select 1 from exhibition_submissions where work_id=:work)
                    or exists(select 1 from exhibition_submission_history where work_id=:work)
            """),
            {"work": work_id},
        )
        if pending_submission_id is not None:
            if model.owner_user_id != actor_id or model.upload_exhibition_id != pending_exhibition:
                return False
        if model.owner_user_id == actor_id:
            if exhibition_work and pending_submission_id is None:
                if not await self._exhibitions.allowed(actor_id, "exhibition_works.edit"):
                    raise ExhibitionError(403, "You do not have permission to edit exhibition works.")
            elif not await self._exhibitions.allowed(actor_id, "works.edit_own"):
                raise ExhibitionError(403, "You do not have permission to edit this artwork.")
        else:
            # Resolve staff permissions against current account and role data, even for
            # previously issued tokens. Do not disclose inaccessible work IDs.
            permission = "exhibition_works.edit_any" if exhibition_work else "works.edit_any"
            if not await self._exhibitions.allowed(actor_id, permission):
                return False
            if exhibition_work:
                eligible = await self._session.scalar(text("""
                    select exists(select 1 from exhibition_submissions s
                        join works w on w.work_id=s.work_id and w.owner_user_id=s.user_id
                        where s.work_id=:work and s.status in ('pending','approved')
                          and (w.upload_exhibition_id is null or s.exhibition_id=w.upload_exhibition_id))
                """), {"work": work_id})
            else:
                eligible = await self._session.scalar(text("""
                    select exists(select 1 from inkfig_internal.regular_work_ids where work_id=:work)
                """), {"work": work_id})
            if not eligible:
                return False
        secondary = data.secondary_type_id
        if "secondary_type_id" not in data.model_fields_set and model.secondary_type_id != data.type_id:
            secondary = model.secondary_type_id
        await self._validate_categories(data.type_id, secondary, (model.type_id, model.secondary_type_id))
        model.type_id = data.type_id
        model.secondary_type_id = secondary
        model.title = data.title.strip()
        model.description = data.description.strip()
        await self._session.execute(
            delete(WorkLinkModel).where(WorkLinkModel.work_id == work_id)
        )
        self._session.add_all(
            WorkLinkModel(
                work_id=work_id,
                url=str(link.url),
                label=link.label.strip() if link.label else None,
                position=position,
            )
            for position, link in enumerate(data.links)
        )
        if previous_work is not None:
            # A metadata-only resubmission must remain different from its rejected parent.
            await self._session.flush()
            if not await self._exhibitions.metadata_changed(previous_work, work_id):
                raise ExhibitionError(422, "Change the artwork or at least one field before resubmitting.")
        await self._session.commit()
        return True

    async def published_original_path(self, work_id: UUID, owner_id: UUID) -> tuple[str, str] | None:
        row = (await self._session.execute(text("""
            select storage_path, storage_bucket from inkfig_internal.visible_works w
            where w.work_id=:id and w.owner_user_id=:owner and (
              w.storage_bucket in ('works-review','inkfig-video-staging')
              or exists(select 1 from inkfig_internal.regular_work_ids ids where ids.work_id=w.work_id))
        """), {"id": work_id, "owner": owner_id})).first()
        return (row.storage_path, row.storage_bucket) if row else None

    async def owned_storage_path(self, work_id: UUID, owner_id: UUID) -> str | None:
        path = await self._session.scalar(
            select(WorkModel.storage_path)
            .where(
                WorkModel.work_id == work_id,
                WorkModel.owner_user_id == owner_id,
                WorkModel.status == "published",
            )
            .with_for_update()
        )
        if path is not None:
            protected = await self._session.scalar(
                text(
                    "select not exists(select 1 from inkfig_internal.regular_work_ids where work_id=:work)"
                ),
                {"work": work_id},
            )
            if protected:
                raise ExhibitionError(
                    409,
                    "This artwork is part of an exhibition. Open the exhibition and request deletion from your submission.",
                )
        return path

    async def delete_owned(self, work_id: UUID, owner_id: UUID) -> bool:
        await media_erasure.before_post_delete(self._session, self._storage, work_id)
        deleted_id = await self._session.scalar(
            delete(WorkModel)
            .where(
                WorkModel.work_id == work_id,
                WorkModel.owner_user_id == owner_id,
            )
            .returning(WorkModel.work_id)
        )
        if deleted_id is None:
            await self._session.rollback()
            return False
        await self._session.commit()
        await media_erasure.after_post_delete(self._session, self._storage, work_id)
        return True

    async def moderation_target(self, work_id: UUID) -> ModeratedWorkTarget | None:
        model = await self._session.scalar(
            select(WorkModel).where(
                WorkModel.work_id == work_id,
                WorkModel.status == "published",
                text("exists(select 1 from inkfig_internal.regular_work_ids ids where ids.work_id=works.work_id)"),
            ).with_for_update()
        )
        if model is None:
            return None
        return ModeratedWorkTarget(
            work_id=model.work_id,
            owner_user_id=model.owner_user_id,
            type_id=model.type_id,
            title=model.title,
            description=model.description,
            storage_bucket=model.storage_bucket,
            storage_path=model.storage_path,
            mime_type=model.mime_type,
        )

    async def delete_moderated(
        self, target: ModeratedWorkTarget, moderator_id: UUID, reason: str
    ) -> bool:
        await media_erasure.before_post_delete(self._session, self._storage, target.work_id)
        self._session.add(
            WorkDeletionAuditModel(
                work_id=target.work_id,
                owner_user_id=target.owner_user_id,
                deleted_by_user_id=moderator_id,
                reason=reason,
                title=target.title,
                description=target.description,
                type_id=target.type_id,
                storage_bucket=target.storage_bucket,
                storage_path=target.storage_path,
                mime_type=target.mime_type,
            )
        )
        deleted_id = await self._session.scalar(
            delete(WorkModel)
            .where(WorkModel.work_id == target.work_id)
            .returning(WorkModel.work_id)
        )
        if deleted_id is None:
            await self._session.rollback()
            return False
        notify_owner = target.owner_user_id != moderator_id
        if notify_owner:
            # A foreign key to the artwork would make the notification disappear on deletion.
            await self._session.execute(
                text("""
                    insert into notifications (
                        recipient_user_id, actor_user_id, event_type,
                        work_title_snapshot, decision_reason, decision_key
                    )
                    values (:owner, :moderator, 'work_deleted', :title, :reason, :key)
                """),
                {
                    "owner": target.owner_user_id,
                    "moderator": moderator_id,
                    "title": target.title,
                    "reason": reason,
                    "key": f"work_deleted:{target.work_id}",
                },
            )
        await self._session.commit()
        await media_erasure.after_post_delete(self._session, self._storage, target.work_id)
        if not notify_owner:
            return True
        try:
            await publish_notifications_changed(self._session, target.owner_user_id)
        except Exception:
            await self._session.rollback()
            logger.exception("Live moderated artwork notification delivery failed")
        return True

    async def save_embedding(
        self, work_id: UUID, embedding: list[float], model_name: str
    ) -> None:
        await self._write_embedding(work_id, embedding, model_name)
        await self._session.commit()

    async def _write_embedding(
        self, work_id: UUID, embedding: list[float], model_name: str
    ) -> None:
        vector = self._vector_literal(embedding)
        await self._session.execute(
            text(
                """
                insert into work_embeddings(work_id, embedding, model_name)
                values (:work_id, cast(:embedding as extensions.vector), :model_name)
                on conflict (work_id) do update set
                    embedding = excluded.embedding,
                    model_name = excluded.model_name,
                    embedded_at = now()
                """
            ),
            {"work_id": work_id, "embedding": vector, "model_name": model_name},
        )
    async def search_published(
        self,
        viewer_id: UUID | None,
        embedding: list[float] | None,
        limit: int,
        type_code: str | None,
        min_similarity: float,
        offset: int,
        owner_id: UUID | None = None,
        *,
        literal_query: str | None = None,
    ) -> list[WorkSearchResponse]:
        filters = ["w.status = 'published'"]
        parameters: dict[str, object] = {
            "viewer": viewer_id,
            "limit": limit,
            "min_similarity": min_similarity,
            "video_min_similarity": VIDEO_SEARCH_MIN_SIMILARITY,
            "offset": offset,
        }
        if owner_id is not None:
            filters.append("w.owner_user_id = :owner_id")
            parameters["owner_id"] = owner_id
        if type_code is not None:
            filters.append(work_category_filter(type_code, parameters))
        if literal_query is not None:
            parameters["literal_query"] = literal_query
            filters.append(
                "(strpos(lower(w.title), lower(:literal_query)) > 0 "
                "or strpos(lower(coalesce(w.description, '')), lower(:literal_query)) > 0)"
            )
            ranked_page = f"""
                with page as (
                    select w.work_id, w.created_at, null::double precision as similarity_score
                    from inkfig_internal.visible_works w
                    join work_types t on t.type_id = w.type_id
                    join user_accounts a on a.user_id = w.owner_user_id and a.account_status = 'active'
                    where {" and ".join(filters)}
                    order by w.created_at desc, w.work_id desc
                    limit :limit offset :offset
                )
            """
        else:
            if embedding is None:
                raise ValueError("Semantic artwork search requires an embedding")
            parameters["embedding"] = self._vector_literal(embedding)
            ranked_page = SEARCH_PAGE_SQL.format(filters=" and ".join(filters))
        rows = (
            await self._session.execute(
                text(
                    f"""
                    {ranked_page}
                    select w.work_id, w.owner_user_id,
                           {work_rating_sql("w.work_id")} as exhibition_rating,
                           {has_work_exhibition_sql("w.work_id")} as has_exhibition,
                           {public_media_sql("w.work_id")} as watermark_prefix,
                           coalesce(p.full_name, 'InkFig artist') as artist_name,
                           p.avatar_object_path as artist_avatar_path,
                           w.type_id, t.name_en, t.name_ar, w.title, w.description,
                           {SECONDARY_CATEGORY_FIELDS},
                           coalesce((select jsonb_agg(jsonb_build_object('url', wl.url, 'label', wl.label) order by wl.position)
                                     from work_links wl where wl.work_id = w.work_id), '[]'::jsonb) as links,
                           w.storage_path, w.mime_type, w.created_at, w.media, w.video_duration_ms,
                           page.similarity_score,
                           likes.like_count, likes.liked,
                           exists(select 1 from work_saves s where s.work_id = w.work_id
                                  and s.user_id = cast(:viewer as uuid)) as saved
                    from page
                    join works w on w.work_id = page.work_id
                    join work_types t on t.type_id = w.type_id
                    left join work_types secondary_type on secondary_type.type_id = w.secondary_type_id
                    left join user_profiles p on p.user_id = w.owner_user_id
                    cross join lateral (
                        select count(*) as like_count,
                               coalesce(bool_or(l.user_id = cast(:viewer as uuid)), false) as liked
                        from work_likes l
                        join user_accounts la on la.user_id = l.user_id and la.account_status = 'active'
                        where l.work_id = w.work_id
                    ) likes
                    order by page.similarity_score desc, page.created_at desc, page.work_id desc
                    """
                ),
                parameters,
            )
        ).mappings()
        return [
            WorkSearchResponse(
                exhibition_rating=r.get("exhibition_rating"),
                has_exhibition=r.get("has_exhibition", False),
                work_id=r.work_id,
                owner_user_id=r.owner_user_id,
                artist_name=r.artist_name,
                artist_avatar_url=self._storage.profile_avatar_url(r.artist_avatar_path),
                type_id=r.type_id,
                secondary_type_id=r.get("secondary_type_id"),
                secondary_type_name_en=r.get("secondary_type_name_en"),
                secondary_type_name_ar=r.get("secondary_type_name_ar"),
                type_name_en=r.name_en,
                type_name_ar=r.name_ar,
                title=r.title,
                description=r.description,
                links=r.links,
                **delivery_media(self._storage, r.storage_path, r.get("watermark_prefix"), r.media),
                video_duration_ms=r.get("video_duration_ms"),
                mime_type=r.mime_type,
                like_count=r.like_count,
                liked_by_me=r.liked,
                saved_by_me=r.saved,
                created_at=r.created_at,
                search_rank=rank,
                similarity_score=float(r.similarity_score) if r.similarity_score is not None else None,
            )
            for rank, r in enumerate(rows, start=offset + 1)
        ]

    async def list_unembedded_paths(self, limit: int) -> list[tuple[UUID, str]]:
        rows = (
            await self._session.execute(
                text(
                    """
                    select w.work_id, w.storage_path
                    from works w
                    join user_accounts a on a.user_id = w.owner_user_id
                      and a.account_status = 'active'
                    left join work_embeddings e on e.work_id = w.work_id
                    where w.status = 'published' and e.work_id is null
                      and exists(select 1 from inkfig_internal.regular_work_ids ids where ids.work_id=w.work_id)
                      and w.photo_upload_key is null
                      and w.mime_type not in ('video/mp4', 'video/webm')
                    order by w.published_at asc nulls first, w.work_id
                    limit :limit
                    """
                ),
                {"limit": limit},
            )
        ).all()
        return [(row.work_id, row.storage_path) for row in rows]

    @staticmethod
    def _vector_literal(embedding: list[float]) -> str:
        if not embedding or any(not math.isfinite(value) for value in embedding):
            raise ValueError("Embedding must contain finite values.")
        return "[" + ",".join(format(value, ".10g") for value in embedding) + "]"
