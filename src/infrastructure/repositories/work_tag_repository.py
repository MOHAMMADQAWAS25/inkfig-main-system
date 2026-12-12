from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


WORK_TAGS_SQL = """
    coalesce((
        select jsonb_agg(jsonb_build_object(
            'key', t.key, 'category', t.category, 'name_en', t.name_en, 'name_ar', t.name_ar
        ) order by wt.position)
        from public.work_tags wt join public.tags t on t.key = wt.tag_key
        where wt.work_id = w.work_id
    ), '[]'::jsonb)
"""

CLASSIFY_TAGS_SQL = """
    with frames as (
        select timestamp_ms, model_name, embedding
        from public.work_video_frame_embeddings
        where work_id = :id and model_name = :model
    ),
    frame_scores as (
        select frame.timestamp_ms, tag.tag_key,
               1 - (frame.embedding operator(extensions.<=>) tag.embedding) as similarity
        from frames frame
        join public.tag_embeddings tag on tag.model_name = frame.model_name
        join public.tags t on t.key = tag.tag_key and t.visual_prompt is not null
    ),
    ranked_frame_tags as (
        select tag_key, similarity, row_number() over (
            partition by timestamp_ms order by similarity desc, tag_key
        ) as frame_rank
        from frame_scores
        where similarity between 0.30 and 1.0
    ),
    qualifying_video_tags as (
        select tag_key, max(similarity) as similarity, count(*) as frame_count
        from ranked_frame_tags
        where frame_rank <= 2
        group by tag_key
        -- Compare integer ratios so exactly 40% qualifies without rounding.
        having count(*) * 5 >= (select count(*) from frames) * 2
    ),
    scores as (
        select tag.tag_key,
               1 - (image.embedding operator(extensions.<=>) tag.embedding) as similarity
        from public.tag_embeddings tag
        join public.tags t on t.key = tag.tag_key and t.visual_prompt is not null
        join public.work_embeddings image on image.model_name = tag.model_name
        where image.work_id = :id and image.model_name = :model
          and not exists (select 1 from frames)
    )
    select tag_key, similarity, frame_count from qualifying_video_tags
    union all
    select tag_key, similarity, 0 as frame_count from scores
    where similarity between 0.30 and 1.0
    order by similarity desc, frame_count desc, tag_key
    limit 5
"""


class SqlAlchemyWorkTagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _insert(self, work_id: UUID, tags: list[tuple[str, float]]) -> None:
        if tags:
            total = sum(score for _, score in tags)
            shares = [0.5 / len(tags) + 0.5 * score / total for _, score in tags]
            await self._session.execute(text("""
                insert into public.work_tags(work_id, tag_key, position, similarity_score, tag_share)
                select :id, key, cast(position - 1 as smallint), score, share
                from unnest(cast(:keys as text[]), cast(:scores as double precision[]),
                            cast(:shares as double precision[]))
                    with ordinality as entry(key, score, share, position)
            """), {
                "id": work_id, "keys": [key for key, _ in tags],
                "scores": [score for _, score in tags], "shares": shares,
            })

    async def missing_prototypes(self, model_name: str) -> list[tuple[str, str]]:
        rows = await self._session.execute(text("""
            select t.key, t.visual_prompt from public.tags t
            where t.visual_prompt is not null and not exists (
                select 1 from public.tag_embeddings e
                where e.tag_key = t.key and e.model_name = :model
            )
            order by t.key
        """), {"model": model_name})
        return [(row.key, row.visual_prompt) for row in rows]

    async def save_prototypes(
        self, model_name: str, keys: Sequence[str], vectors: Sequence[list[float]]
    ) -> None:
        if len(keys) != len(vectors):
            raise ValueError("One vector is required per tag.")
        await self._session.execute(text("""
            insert into public.tag_embeddings(tag_key, model_name, embedding)
            values (:key, :model, cast(:vector as extensions.vector))
            on conflict (tag_key, model_name) do nothing
        """), [
            {"key": key, "model": model_name, "vector": str(vector)}
            for key, vector in zip(keys, vectors, strict=True)
        ])
        await self._session.commit()

    async def classify(self, work_id: UUID, model_name: str) -> bool:
        async with self._session.begin():
            return await self._classify(work_id, model_name)

    async def classify_in_transaction(self, work_id: UUID, model_name: str) -> bool:
        return await self._classify(work_id, model_name)

    async def rescore(self, work_id: UUID, model_name: str, before: datetime) -> bool:
        async with self._session.begin():
            return await self._classify(work_id, model_name, rescore_before=before)

    async def _classify(
        self, work_id: UUID, model_name: str, *, rescore_before: datetime | None = None
    ) -> bool:
        replace_existing = await self._session.scalar(text("""
            select w.tags_reviewed or w.tags_scored_at is not null from public.works w
            join public.work_embeddings image on image.work_id = w.work_id
            where w.work_id = :id and w.status = 'published'
              and (
                  w.tags_scored_at is null or w.tags_reviewed
                  or w.tags_scored_at < cast(:rescore_before as timestamptz)
              )
              and image.model_name = :model
              and exists (select 1 from public.tag_embeddings t where t.model_name = :model)
              and not exists (
                select 1 from public.tags t where t.visual_prompt is not null
                and not exists (select 1 from public.tag_embeddings p
                  where p.model_name = :model and p.tag_key = t.key)
              )
            for update of w
        """), {"id": work_id, "model": model_name, "rescore_before": rescore_before})
        if replace_existing is None:
            return False
        rows = await self._session.execute(
            text(CLASSIFY_TAGS_SQL), {"id": work_id, "model": model_name}
        )
        if replace_existing:
            await self._session.execute(text(
                "delete from public.work_tags where work_id = :id"
            ), {"id": work_id})
        await self._insert(work_id, [(row.tag_key, row.similarity) for row in rows])
        await self._session.execute(text(
            "update public.works set tags_reviewed = false, "
            "tags_scored_at = clock_timestamp() where work_id = :id"
        ), {"id": work_id})
        return True
