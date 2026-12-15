"""Private, owner-scoped exhibition revisions. Only new attempts get new media keys."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import text

from src.entities.dto.exhibitions import ExhibitionError, SubmissionAttempt
from src.entities.dto.works import UpdateWorkRequest
from src.entities.exceptions.works import StorageUploadError, WorkTypeNotFoundError
from src.entities.work_video_rules import R2_VIDEO_PREFIX, R2_STAGING_BUCKET
from src.infrastructure.integrations.notification_realtime import publish_exhibition_updates
from src.infrastructure.integrations.watermark_queue import notify_media_change

if TYPE_CHECKING:
    from src.infrastructure.repositories.exhibition_repository import SqlAlchemyExhibitionRepository


async def attempts(repo: SqlAlchemyExhibitionRepository, exhibition: UUID, selected: UUID,
                   owner: UUID | None) -> list[SubmissionAttempt]:
    # Walk in both directions starting at a scoped ID. Include no signed URLs
    # here. Preview each selected work through the existing authorization gate.
    rows = (await repo.session.execute(text("""
        with recursive parents as (
            select s.* from exhibition_submissions s
            where s.exhibition_id=:eid and s.submission_id=:sid
              and (cast(:owner as uuid) is null or s.user_id=:owner)
            union all
            select p.* from parents c join exhibition_submissions p
              on p.submission_id=c.resubmitted_from_id and p.exhibition_id=c.exhibition_id
             and p.user_id=c.user_id and p.attempt_number<c.attempt_number
        ), chain as (
            select * from parents where resubmitted_from_id is null
            union all
            select c.* from chain p join exhibition_submissions c
              on c.resubmitted_from_id=p.submission_id and c.exhibition_id=p.exhibition_id
             and c.user_id=p.user_id and c.attempt_number>p.attempt_number
        )
        select s.*, exists(select 1 from inkfig_internal.exhibition_media_deletions d where d.work_id=s.work_id) media_removed,
               lead(s.submission_id) over(order by s.attempt_number) next_submission_id,
               case when cast(:owner as uuid) is null then r.full_name end reviewer_name
        from chain s left join user_profiles r on r.user_id=s.reviewer_user_id
        order by s.attempt_number
    """), {"eid": exhibition, "sid": selected, "owner": owner})).mappings().all()
    if not rows:
        raise ExhibitionError(404, "Submission not found.")
    return [SubmissionAttempt.model_validate(row) for row in rows]


async def reuse_media(repo: SqlAlchemyExhibitionRepository, exhibition: UUID, source: UUID,
                      owner: UUID, data: UpdateWorkRequest) -> UUID:
    from src.infrastructure.integrations.r2_images import R2ImageStorage
    from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository

    await repo.validate_upload(exhibition, owner)
    parent = await repo.require_rejected(exhibition, owner, source)
    storage = repo.works
    if parent.get("media_removed") or not isinstance(storage, R2ImageStorage):
        raise ExhibitionError(409, "Replace the file to resubmit this artwork.")
    try:
        await SqlAlchemyWorkRepository(repo.session, storage)._validate_categories(data.type_id, data.secondary_type_id)
    except WorkTypeNotFoundError as error:
        raise ExhibitionError(422, "The selected work type is unavailable.") from error
    old = str(parent["storage_path"])
    video = old.startswith(R2_VIDEO_PREFIX)
    if parent["storage_bucket"] != (R2_STAGING_BUCKET if video else "works-review"):
        raise ExhibitionError(409, "Replace the file to resubmit this artwork.")
    work = uuid4()
    path = (R2_VIDEO_PREFIX if video else "") + f"{owner}/{work}." + old.rsplit(".", 1)[-1]
    args: dict[str, Any] = {
        "work": work, "previous": parent["work_id"], "source": source, "path": path,
        "title": data.title.strip(), "description": data.description.strip(),
        "primary": data.type_id, "secondary": data.secondary_type_id, "eid": exhibition,
        "media": json.dumps(parent["media"]).replace(old, path) if parent["media"] else None,
    }
    await repo.session.execute(text("""
        insert into works(work_id, owner_user_id, upload_exhibition_id, resubmission_source_id,
            type_id,secondary_type_id,title,description,status,storage_bucket,storage_path,
            mime_type,file_size,video_duration_ms,media,tags_reviewed,tags_scored_at)
        select :work, owner_user_id,:eid,:source,:primary,:secondary,:title,:description,
            'draft',storage_bucket,:path,mime_type,file_size,video_duration_ms,cast(:media as jsonb),
            tags_reviewed,tags_scored_at from works where work_id=:previous
    """), args)
    if data.links:
        await repo.session.execute(text("""
            insert into work_links(work_id,url,label,position) values (:work,:url,:label,:position)
        """), [{"work": work, "url": str(link.url), "label": (link.label or "").strip() or None,
                "position": index} for index, link in enumerate(data.links)])
    if not await repo.metadata_changed(parent["work_id"], work):
        raise ExhibitionError(422, "Change the artwork or at least one field before resubmitting.")
    # Only immutable private bytes are reused. Do not transfer approvals, votes or watermarks.
    for table, columns in (
        ("work_embeddings", "embedding, model_name"),
        ("work_video_frame_embeddings", "timestamp_ms, model_name, embedding"),
        ("work_tags", "tag_key, position, similarity_score, tag_share"),
    ):
        await repo.session.execute(text(f"""
            insert into {table}(work_id,{columns})
            select :work,{columns} from {table} where work_id=:previous
        """), args)
    await repo.session.execute(text("""
        insert into work_content_reviews(work_id,owner_user_id,title,scope,flagged_captions,video_timestamp_ms)
        select :work, owner_user_id, :title, 'exhibition', flagged_captions,video_timestamp_ms
        from work_content_reviews where work_id=:previous and scope='exhibition'
    """), args)
    try:
        keys = await storage.clone_exhibition(old, path)
    except StorageUploadError as error:
        raise ExhibitionError(503, "Could not copy the original. Retry or replace the file.") from error
    try:
        submission = await repo.stage_upload_submission(exhibition, owner, work, reused=True)
        await repo.session.execute(text("""
            update works set status='published', published_at=clock_timestamp() where work_id=:work
        """), args)
    except Exception:
        await repo.session.rollback()
        await storage.discard_clone(keys)
        raise
    # A lost commit acknowledgement must never delete a potentially committed object.
    await repo.session.commit()
    if video:
        await notify_media_change(submission=submission)
    await publish_exhibition_updates(repo.session, exhibition, owner)
    return submission
