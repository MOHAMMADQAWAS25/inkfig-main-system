from contextlib import closing
import sqlite3
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import TextClause

from src.app.services.work_tag_service import WorkTagService
from src.entities.dto.works import CreateWorkUploadRequest, UpdateWorkRequest, WorkResponse
from src.infrastructure.repositories.work_tag_repository import (
    CLASSIFY_TAGS_SQL,
    SqlAlchemyWorkTagRepository,
)


@pytest.mark.parametrize("request_model", [CreateWorkUploadRequest, UpdateWorkRequest])
def test_legacy_client_cannot_set_tags(
    request_model: type[CreateWorkUploadRequest] | type[UpdateWorkRequest],
) -> None:
    work = request_model.model_validate({
        "type_id": uuid4(), "title": "Moon", "mime_type": "image/png",
        "file_name": "moon.png", "file_size": 400, "tag_keys": ["cars"],
    })
    assert "tag_keys" not in work.model_dump()


def test_public_work_schema_has_no_tags() -> None:
    assert "tags" not in WorkResponse.model_fields


class Repository:
    def __init__(self) -> None:
        self.missing = [("moon", "The moon is prominent.")]
        self.saved: list[tuple[str, list[str], list[list[float]]]] = []

    async def missing_prototypes(self, model_name: str) -> list[tuple[str, str]]:
        return self.missing

    async def save_prototypes(
        self, model_name: str, keys: list[str], vectors: list[list[float]]
    ) -> None:
        self.saved.append((model_name, keys, vectors))
        self.missing = []

    async def classify(self, work_id: object, model_name: str) -> bool:
        return model_name == "test-model"


class Provider:
    model_name = "test-model"

    async def embed_tag_queries(self, queries: list[str]) -> list[list[float]]:
        assert queries == ["The moon is prominent."]
        return [[0.25, 0.5]]


@pytest.mark.asyncio
async def test_catalog_is_embedded_once_and_assignment_uses_the_same_model() -> None:
    repository = Repository()
    service = WorkTagService(repository, Provider())
    await service.prepare_catalog()
    await service.prepare_catalog()
    assert repository.saved == [("test-model", ["moon"], [[0.25, 0.5]])]
    assert await service.assign(uuid4())


@pytest.mark.asyncio
async def test_classification_keeps_top_five_tags_above_absolute_cutoff() -> None:
    work_id = uuid4()
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript("""
            attach database ':memory:' as public;
            create table public.tags (key text, visual_prompt text);
            create table public.tag_embeddings (tag_key text, model_name text, embedding real);
            create table public.work_embeddings (work_id text, model_name text, embedding real);
            create table public.work_video_frame_embeddings (
                work_id text, timestamp_ms integer, model_name text, embedding real
            );
        """)
        database.execute(
            "insert into public.work_embeddings values (?, 'test-model', 0)",
            (str(work_id),),
        )
        tag_scores = [
            ("moon", 0.56), ("night_sky", 0.42), ("mountains", 0.40),
            ("stars", 0.37), ("trees", 0.34), ("flowers", 0.30),
            ("silhouette", 0.29),
        ]
        database.executemany(
            "insert into public.tags values (?, 'prompt')",
            [(key,) for key, _ in tag_scores],
        )
        database.executemany(
            "insert into public.tag_embeddings values (?, 'test-model', ?)",
            [(key, score) for key, score in tag_scores],
        )

        def query_keys(statement: TextClause, parameters: dict[str, UUID | str]) -> list[SimpleNamespace]:
            # Use fixture cosine scores in place of PostgreSQL's vector distance.
            query = str(statement).replace(
                "1 - (image.embedding operator(extensions.<=>) tag.embedding)",
                "tag.embedding",
            ).replace(
                "1 - (frame.embedding operator(extensions.<=>) tag.embedding)",
                "tag.embedding",
            )
            return [
                SimpleNamespace(tag_key=key, similarity=score)
                for key, score, _ in database.execute(
                    query, {"id": str(parameters["id"]), "model": parameters["model"]}
                )
            ]

        session = AsyncMock(spec=AsyncSession)
        session.scalar.return_value = False
        async def execute_statement(
            statement: TextClause, parameters: dict[str, UUID | str],
        ) -> list[SimpleNamespace]:
            return query_keys(statement, parameters) if str(statement) == CLASSIFY_TAGS_SQL else []

        session.execute.side_effect = execute_statement
        repository = SqlAlchemyWorkTagRepository(session)
        assert await repository._classify(work_id, "test-model")
        _, parameters = session.execute.await_args_list[1].args
        assert parameters["keys"] == ["moon", "night_sky", "mountains", "stars", "trees"]
        assert parameters["scores"] == [0.56, 0.42, 0.40, 0.37, 0.34]
        assert sum(parameters["shares"]) == pytest.approx(1.0)
        assert parameters["shares"][0] > parameters["shares"][1]

        database.execute("delete from public.tag_embeddings where embedding > 0.30")
        session.execute.reset_mock()
        assert await repository._classify(work_id, "test-model")
        _, parameters = session.execute.await_args_list[1].args
        assert parameters["keys"] == ["flowers"]


def test_video_tags_need_two_of_five_frames_and_use_the_best_surviving_score() -> None:
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript("""
            attach database ':memory:' as public;
            create table public.tags (key text, visual_prompt text);
            create table public.tag_embeddings (tag_key text, model_name text, embedding text);
            create table public.work_embeddings (work_id text, model_name text, embedding integer);
            create table public.work_video_frame_embeddings (
                work_id text, timestamp_ms integer, model_name text, embedding integer
            );
        """)
        database.executemany(
            "insert into public.work_video_frame_embeddings values ('video', ?, 'test-model', ?)",
            [(i * 2000, i) for i in range(10)],
        )
        database.execute("insert into public.work_video_frame_embeddings values ('video', 21000, 'old-model', 10)")
        database.execute("insert into public.work_embeddings values ('video', 'test-model', -1)")
        scores = {
            "cat": [0.90] * 3 + [0.29] * 7,
            "garden": [0.60] * 4 + [0.29] * 6,
            "tree": [0.29] * 3 + [0.60] * 5 + [0.29] * 2,
            "flower": [0.29] * 4 + [0.30] * 6,
            "weed": [0.40] * 4 + [0.29] * 6,
        }
        database.executemany("insert into public.tags values (?, 'prompt')", [(key,) for key in scores])
        database.executemany(
            "insert into public.tag_embeddings values (?, 'test-model', ?)",
            [(key, key) for key in scores],
        )
        database.create_function("test_similarity", 2, lambda frame, tag: scores[tag][frame])
        query = CLASSIFY_TAGS_SQL.replace(
            "1 - (frame.embedding operator(extensions.<=>) tag.embedding)",
            "test_similarity(frame.embedding, tag.embedding)",
        ).replace("1 - (image.embedding operator(extensions.<=>) tag.embedding)", "0.99")
        rows = database.execute(query, {"id": "video", "model": "test-model"}).fetchall()
        assert rows == [("tree", 0.60, 5), ("garden", 0.60, 4), ("flower", 0.30, 6)]

        database.execute("delete from public.tags where key != 'cat'")
        assert database.execute(query, {"id": "video", "model": "test-model"}).fetchall() == []
