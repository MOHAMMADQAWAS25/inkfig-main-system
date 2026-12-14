from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.entities.dto.works import CreateWorkUploadRequest, UpdateWorkRequest
from src.entities.exceptions.works import WorkTypeNotFoundError
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository


@pytest.mark.parametrize("upload", [False, True])
def test_category_selection_requires_primary_and_rejects_duplicates(upload: bool) -> None:
    first, second = uuid4(), uuid4()
    fields: dict[str, object] = {"title": "Test artwork"}
    if upload:
        fields.update(file_name="art.png", mime_type="image/png", file_size=42)
    model = CreateWorkUploadRequest if upload else UpdateWorkRequest
    assert model.model_validate({**fields, "type_id": first}).secondary_type_id is None
    assert model.model_validate({**fields, "type_id": first, "secondary_type_id": second}).secondary_type_id == second
    with pytest.raises(ValidationError):
        model.model_validate({**fields, "secondary_type_id": second})
    with pytest.raises(ValidationError, match="categories must be distinct"):
        model.model_validate({**fields, "type_id": first, "secondary_type_id": first})


@pytest.mark.asyncio
async def test_both_categories_must_exist_and_be_active() -> None:
    session = AsyncMock(spec=AsyncSession)
    storage = AsyncMock(spec=SupabaseWorkStorage)
    repo = SqlAlchemyWorkRepository(session, storage)
    first, second = uuid4(), uuid4()
    session.scalar.return_value = 2
    await repo._validate_categories(first, second)
    query = session.scalar.await_args.args[0]
    assert "is_active IS true" in str(query)
    assert {first, second} in [set(value) for value in query.compile().params.values() if isinstance(value, list)]
    session.scalar.return_value = 1
    with pytest.raises(WorkTypeNotFoundError):
        await repo._validate_categories(first, second)
