from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.entities.dto.works import CreateWorkTypeRequest, UpdateWorkTypeRequest, WorkTypeResponse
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

@pytest.mark.parametrize(
    ("role", "permissions", "found", "status"),
    [
        (None, (), True, 401),
        ("supervisor", ("exhibitions.manage",), True, 403),
        ("admin", ("work_types.create",), True, 403),
        ("admin", ("work_types.delete",), False, 404),
        ("admin", ("work_types.delete",), True, 204),
        ("system_administrator", ("work_types.delete",), True, 204),
    ],
)
def test_delete_category_has_its_own_permission(
    role: str | None, permissions: tuple[str, ...], found: bool, status: int,
) -> None:
    app = create_app()
    service = AsyncMock()
    service.delete_type.return_value = found
    app.dependency_overrides[get_work_service] = lambda: service
    principal = AuthenticatedPrincipal(uuid4(), role, frozenset(permissions)) if role else None
    app.dependency_overrides[get_optional_principal] = lambda: principal
    category_id = uuid4()
    assert TestClient(app).delete(f"/api/v1/works/types/{category_id}").status_code == status
    if status in (204, 404):
        service.delete_type.assert_awaited_once_with(category_id)
    else:
        service.delete_type.assert_not_awaited()


@pytest.mark.parametrize(
    ("role", "permissions", "found", "status"),
    [
        (None, (), True, 401),
        ("user", (), True, 403),
        ("supervisor", ("exhibitions.manage",), True, 403),
        ("admin", ("work_types.create", "work_types.delete"), True, 403),
        ("admin", ("work_types.edit",), False, 404),
        ("admin", ("work_types.edit",), True, 200),
        ("system_administrator", ("work_types.edit",), True, 200),
    ],
)
def test_edit_category_has_its_own_permission(
    role: str | None, permissions: tuple[str, ...], found: bool, status: int,
) -> None:
    app = create_app()
    service = AsyncMock()
    category_id = uuid4()
    updated = WorkTypeResponse(
        type_id=category_id, code="graphic-design", name_en="Brand Design", name_ar="تصميم الهوية"
    )
    service.update_type.return_value = updated if found else None
    app.dependency_overrides[get_work_service] = lambda: service
    principal = AuthenticatedPrincipal(uuid4(), role, frozenset(permissions)) if role else None
    app.dependency_overrides[get_optional_principal] = lambda: principal
    response = TestClient(app).patch(
        f"/api/v1/works/types/{category_id}",
        json={"name_en": " Brand   Design ", "name_ar": updated.name_ar},
    )
    assert response.status_code == status
    if status in (200, 404):
        service.update_type.assert_awaited_once_with(
            category_id, UpdateWorkTypeRequest(name_en="Brand Design", name_ar=updated.name_ar)
        )
    else:
        service.update_type.assert_not_awaited()
    if status == 200:
        assert response.json() == updated.model_dump(mode="json")
