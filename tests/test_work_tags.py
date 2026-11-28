from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.app.services.work_tag_service import WorkTagService
from src.entities.dto.work_tags import WorkTag, WorkTagSelection


@pytest.mark.parametrize("keys", [
    ["moon", "moon"],
    ["Moon"],
    ["a", "b", "c", "d", "e", "f"],
])
def test_tag_selection_rejects_invalid_keys(keys: list[str]) -> None:
    with pytest.raises(ValidationError):
        WorkTagSelection(tag_keys=keys)


def test_missing_and_cleared_tags_are_distinct() -> None:
    assert WorkTagSelection().tag_keys is None
    assert WorkTagSelection(tag_keys=[]).tag_keys == []


class Repository:
    def __init__(self) -> None:
        self.missing = [("moon", "The moon is prominent.")]
        self.saved: list[tuple[str, list[str], list[list[float]]]] = []

    async def list_tags(self) -> list[WorkTag]:
        return []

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
