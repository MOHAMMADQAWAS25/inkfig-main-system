from uuid import uuid4

import pytest

from src.app.services.work_tag_service import WorkTagService
from src.entities.dto.works import CreateWorkUploadRequest, UpdateWorkRequest, WorkResponse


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
