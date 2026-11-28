from typing import Protocol
from uuid import UUID

from src.entities.dto.work_tags import WorkTag


class WorkTagRepository(Protocol):
    async def list_tags(self) -> list[WorkTag]: ...
    async def missing_prototypes(self, model_name: str) -> list[tuple[str, str]]: ...
    async def save_prototypes(
        self, model_name: str, keys: list[str], vectors: list[list[float]]
    ) -> None: ...
    async def classify(self, work_id: UUID, model_name: str) -> bool: ...


class TagEmbeddingProvider(Protocol):
    model_name: str

    async def embed_tag_queries(self, queries: list[str]) -> list[list[float]]: ...


class WorkTagService:
    def __init__(
        self, repository: WorkTagRepository, embeddings: TagEmbeddingProvider | None
    ) -> None:
        self._repository = repository
        self._embeddings = embeddings

    async def list_tags(self) -> list[WorkTag]:
        return await self._repository.list_tags()

    async def prepare_catalog(self) -> None:
        if self._embeddings is None:
            raise RuntimeError("Automatic artwork tags require the Voyage embedding provider.")
        model = self._embeddings.model_name
        pending = await self._repository.missing_prototypes(model)
        if pending:
            keys = [key for key, _ in pending]
            vectors = await self._embeddings.embed_tag_queries([prompt for _, prompt in pending])
            await self._repository.save_prototypes(model, keys, vectors)

    async def assign(self, work_id: UUID) -> bool:
        if self._embeddings is None:
            return False
        return await self._repository.classify(work_id, self._embeddings.model_name)
