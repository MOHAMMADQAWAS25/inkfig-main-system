"""Populate the visual catalog and tag existing public artworks in bounded pages."""

import argparse
import asyncio
from datetime import datetime
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import text

from src.app.services.work_tag_service import WorkTagService
from src.infrastructure.config.settings import get_settings
from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.integrations.voyage_embeddings import VoyageMultimodalEmbeddingClient
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository
from src.infrastructure.repositories.work_tag_repository import (
    SqlAlchemyWorkTagRepository,
    WORK_TAGS_SQL,
)


async def run(
    report_path: Path | None,
    *,
    prepare_only: bool = False,
    rescore_before: datetime | None = None,
) -> None:
    settings = get_settings()
    provider = VoyageMultimodalEmbeddingClient(
        settings.voyage_api_key, settings.voyage_secret_id,
        settings.voyage_model, settings.voyage_embedding_dimension,
    )
    storage = SupabaseWorkStorage(
        settings.supabase_url, settings.supabase_secret_key, settings.works_bucket
    )
    reports: list[dict[str, object]] = []
    errors: list[str] = []
    rescored = 0
    async with get_session_factory()() as session:
        repository = SqlAlchemyWorkTagRepository(session)
        tags = WorkTagService(repository, provider)
        works = SqlAlchemyWorkRepository(session, storage)
        await tags.prepare_catalog()
        if prepare_only:
            print("Visual tag catalog is ready.")
            return
        if report_path is None:
            raise ValueError("A report path is required when scoring artworks.")

        after = UUID(int=0)
        while True:
            rows = (await session.execute(text("""
                select w.work_id, w.storage_path, e.model_name
                from public.works w
                join public.user_accounts owner on owner.user_id = w.owner_user_id
                    and owner.account_status = 'active'
                left join public.work_embeddings e on e.work_id = w.work_id
                where w.status = 'published' and w.work_id in (select work_id from inkfig_internal.regular_work_ids)
                    and (
                        (cast(:rescore_before as timestamptz) is null
                            and (w.tags_scored_at is null or w.tags_reviewed))
                        or (cast(:rescore_before as timestamptz) is not null
                            and w.created_at < :rescore_before and e.model_name = :model
                            and (w.tags_scored_at is null or w.tags_scored_at < :rescore_before))
                    )
                    and w.work_id > :after
                order by w.work_id limit 25
            """), {
                "after": after, "rescore_before": rescore_before, "model": provider.model_name,
            })).all()
            await session.commit()
            if not rows:
                break
            for row in rows:
                after = row.work_id
                try:
                    if rescore_before is not None:
                        if await repository.rescore(row.work_id, provider.model_name, rescore_before):
                            rescored += 1
                        continue
                    if row.model_name != provider.model_name:
                        embedding = await provider.embed_image(storage.public_url(row.storage_path))
                        await works.save_embedding(row.work_id, embedding, provider.model_name)
                    await tags.assign(row.work_id)
                except Exception as error:
                    await session.rollback()
                    errors.append(f"{row.work_id}: {type(error).__name__}")

        after = UUID(int=0)
        while True:
            page = (await session.execute(text(f"""
                select w.work_id, w.title, {WORK_TAGS_SQL} as tags,
                    case when w.tags_reviewed then 'reviewed'
                         when w.tags_scored_at is not null then 'scored'
                         else 'pending' end as state
                from public.works w
                join public.user_accounts owner on owner.user_id = w.owner_user_id
                    and owner.account_status = 'active'
                where w.status = 'published' and w.work_id > :after
                order by w.work_id limit 100
            """), {"after": after})).mappings().all()
            if not page:
                break
            reports.extend(dict(row) for row in page)
            after = page[-1]["work_id"]
    report_path.write_text(
        json.dumps(
            {"works": reports, "errors": errors, "rescored": rescored},
            ensure_ascii=False, default=str,
        ),
        encoding="utf-8",
    )
    print(f"Reported {len(reports)} public artworks; {rescored} rescored; {len(errors)} tagging failures.")
    if errors:
        raise RuntimeError("Some artworks remain eligible for a later retry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare-only", action="store_true", help="Generate missing visual tag vectors.")
    mode.add_argument(
        "--rescore-before", type=datetime.fromisoformat, metavar="TIMESTAMP",
        help="Rescore older artwork using only already stored image embeddings for this model.",
    )
    options = parser.parse_args()
    if not options.prepare_only and options.report is None:
        parser.error("--report is required when scoring artworks.")
    if options.rescore_before is not None and options.rescore_before.utcoffset() is None:
        parser.error("--rescore-before requires a timezone-aware ISO 8601 timestamp.")
    asyncio.run(run(
        options.report, prepare_only=options.prepare_only, rescore_before=options.rescore_before,
    ))
