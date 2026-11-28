from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.work_tags import UnknownWorkTagError, WorkTag


WORK_TAGS_SQL = """
    coalesce((
        select jsonb_agg(jsonb_build_object(
            'key', t.key, 'category', t.category, 'name_en', t.name_en, 'name_ar', t.name_ar
        ) order by wt.position)
        from public.work_tags wt join public.tags t on t.key = wt.tag_key
        where wt.work_id = w.work_id
    ), '[]'::jsonb)
"""


class SqlAlchemyWorkTagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tags(self) -> list[WorkTag]:
        rows = await self._session.execute(text(
            "select key, category, name_en, name_ar from public.tags order by category, name_en"
        ))
        return [WorkTag.model_validate(row) for row in rows.mappings()]

    async def replace_reviewed(self, work_id: UUID, keys: list[str]) -> None:
        rows = await self._session.scalars(text(
            "select key from public.tags where key = any(cast(:keys as text[]))"
        ), {"keys": keys})
        if set(rows) != set(keys):
            raise UnknownWorkTagError
        # Serialize this change against automatic scoring and edits to the same work.
        await self._session.execute(text(
            "update public.works set tags_reviewed = true where work_id = :id"
        ), {"id": work_id})
        await self._session.execute(text(
            "delete from public.work_tags where work_id = :id"
        ), {"id": work_id})
        await self._insert(work_id, keys)

    async def _insert(self, work_id: UUID, keys: list[str]) -> None:
        if keys:
            await self._session.execute(text("""
                insert into public.work_tags(work_id, tag_key, position)
                select :id, key, cast(position - 1 as smallint)
                from unnest(cast(:keys as text[])) with ordinality as entry(key, position)
            """), {"id": work_id, "keys": keys})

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

    async def _classify(self, work_id: UUID, model_name: str) -> bool:
        pending = await self._session.scalar(text("""
            select w.work_id from public.works w
            join public.work_embeddings image on image.work_id = w.work_id
            where w.work_id = :id and w.status = 'published' and not w.tags_reviewed
              and w.tags_scored_at is null and image.model_name = :model
              and exists (select 1 from public.tag_embeddings t where t.model_name = :model)
              and not exists (
                select 1 from public.tags t where t.visual_prompt is not null
                and not exists (select 1 from public.tag_embeddings p
                  where p.model_name = :model and p.tag_key = t.key)
              )
            for update of w
        """), {"id": work_id, "model": model_name})
        if pending is None:
            return False
        keys = await self._session.scalars(text("""
            with scores as (
                select tag.tag_key,
                       1 - (image.embedding operator(extensions.<=>) tag.embedding) as similarity
                from public.tag_embeddings tag
                join public.tags t on t.key = tag.tag_key and t.visual_prompt is not null
                join public.work_embeddings image on image.model_name = tag.model_name
                where image.work_id = :id
            )
            select tag_key from scores
            where similarity >= greatest(0.30, (select max(similarity) from scores) - 0.12)
            order by similarity desc, tag_key
            limit 5
        """), {"id": work_id})
        await self._insert(work_id, list(keys))
        await self._session.execute(text(
            "update public.works set tags_scored_at = clock_timestamp() where work_id = :id"
        ), {"id": work_id})
        return True
