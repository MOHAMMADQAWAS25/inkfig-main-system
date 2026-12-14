from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.entities.dto.works import CreateWorkTypeRequest, WorkTypeResponse
from src.interface.dependencies.authentication import AuthenticatedPrincipal, get_optional_principal
from src.interface.dependencies.works import get_work_service
from src.main import create_app


@pytest.mark.parametrize(
    ("role", "permissions", "status"),
    [
        (None, (), 401),
        ("user", ("works.upload",), 403),
        ("supervisor", ("exhibitions.manage",), 403),
        ("admin", (), 403),
        ("admin", ("work_types.create",), 201),
        ("system_administrator", ("system.manage", "work_types.create"), 201),
    ],
)
def test_create_category_requires_permission(role: str | None, permissions: tuple[str, ...], status: int) -> None:
    app = create_app()
    service = AsyncMock()
    created = WorkTypeResponse(type_id=uuid4(), code="graphic-design", name_en="Graphic Design", name_ar="تصميم جرافيكي")
    service.create_type.return_value = created
    app.dependency_overrides[get_work_service] = lambda: service
    principal = AuthenticatedPrincipal(uuid4(), role, frozenset(permissions)) if role else None
    app.dependency_overrides[get_optional_principal] = lambda: principal
    response = TestClient(app).post(
        "/api/v1/works/types", json={"name_en": " Graphic   Design ", "name_ar": created.name_ar},
    )
    assert response.status_code == status
    if status == 201:
        assert response.json() == created.model_dump(mode="json")
        service.create_type.assert_awaited_once_with(
            CreateWorkTypeRequest(name_en="Graphic Design", name_ar=created.name_ar)
        )
    else:
        service.create_type.assert_not_awaited()


def test_duplicate_and_invalid_category_requests() -> None:
    app = create_app()
    service = AsyncMock()
    service.create_type.return_value = None
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        uuid4(), "admin", frozenset({"work_types.create"}),
    )
    client = TestClient(app)
    assert client.post("/api/v1/works/types", json={"name_en": "  ", "name_ar": "تصميم"}).status_code == 422
    service.create_type.assert_not_awaited()
    assert client.post("/api/v1/works/types", json={"name_en": "Video", "name_ar": "فيديو"}).status_code == 409
    assert CreateWorkTypeRequest(name_en=" Graphic   Design ", name_ar=" تصميم ").code == "graphic-design"
