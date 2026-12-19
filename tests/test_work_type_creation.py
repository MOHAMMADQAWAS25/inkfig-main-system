from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.entities.dto.works import CreateWorkTypeRequest, UpdateWorkTypeRequest, WorkTypeResponse, WorkTypeGroupResponse
from src.entities.exceptions.works import WorkTypeGroupNotEmptyError, WorkTypeGroupNotFoundError, WorkTypeGroupPermissionError
from src.interface.dependencies.authentication import AuthenticatedPrincipal, get_optional_principal
from src.interface.dependencies.works import get_work_service
from src.main import create_app


@pytest.mark.parametrize(("permissions", "failure", "status"), [
    (None, None, 401),
    (("work_types.delete",), None, 403),
    (("work_type_groups.manage",), WorkTypeGroupNotFoundError, 404),
    (("work_type_groups.manage",), WorkTypeGroupNotEmptyError, 409),
    (("work_type_groups.manage",), None, 204),
    (("system.manage",), None, 403),
])
def test_delete_category_group_requires_permission_and_an_empty_group(
    permissions: tuple[str, ...] | None, failure: type[Exception] | None, status: int,
) -> None:
    app = create_app()
    service = AsyncMock()
    service.delete_type_group.side_effect = failure
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: None if permissions is None else AuthenticatedPrincipal(
        uuid4(), "admin", frozenset(permissions),
    )
    group_id = uuid4()
    response = TestClient(app).delete(f"/api/v1/works/types/groups/{group_id}")
    assert response.status_code == status
    if status == 204:
        assert response.content == b""
    if status == 409:
        assert "archived" in response.json()["detail"]
    if status in (401, 403):
        service.delete_type_group.assert_not_awaited()
    else:
        service.delete_type_group.assert_awaited_once_with(group_id)


GROUP = WorkTypeGroupResponse(group_id=uuid4(), name_en="Art", name_ar="فن", position=0)


@pytest.mark.parametrize(
    ("role", "permissions", "status"),
    [
        (None, (), 401),
        ("user", ("works.upload",), 403),
        ("supervisor", ("exhibitions.manage",), 403),
        ("admin", (), 403),
        ("admin", ("work_types.create",), 403),
        ("admin", ("work_types.create", "work_type_groups.manage"), 201),
        ("system_administrator", ("system.manage", "work_types.create"), 403),
        ("system_administrator", ("work_types.create", "work_type_groups.manage"), 201),
    ],
)
def test_create_category_requires_permission(role: str | None, permissions: tuple[str, ...], status: int) -> None:
    app = create_app()
    service = AsyncMock()
    created = WorkTypeResponse(type_id=uuid4(), code="graphic-design", name_en="Graphic Design", name_ar="تصميم جرافيكي", group=GROUP, position=1, direct_selection=False)
    service.create_type.return_value = created
    app.dependency_overrides[get_work_service] = lambda: service
    principal = AuthenticatedPrincipal(uuid4(), role, frozenset(permissions)) if role else None
    app.dependency_overrides[get_optional_principal] = lambda: principal
    response = TestClient(app).post(
        "/api/v1/works/types", json={"name_en": " Graphic   Design ", "name_ar": created.name_ar, "group_id": str(GROUP.group_id)},
    )
    assert response.status_code == status
    if status == 201:
        assert response.json() == created.model_dump(mode="json")
        service.create_type.assert_awaited_once_with(
            CreateWorkTypeRequest(name_en="Graphic Design", name_ar=created.name_ar, group_id=GROUP.group_id)
        )
    else:
        service.create_type.assert_not_awaited()


def test_category_creation_requires_existing_group() -> None:
    app = create_app()
    service = AsyncMock()
    service.create_type.side_effect = WorkTypeGroupNotFoundError
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        uuid4(), "admin", frozenset({"work_types.create", "work_type_groups.manage"}),
    )
    client = TestClient(app)
    names = {"name_en": "Graphic Design", "name_ar": "تصميم"}
    assert client.post("/api/v1/works/types", json=names).status_code == 422
    service.create_type.assert_not_awaited()
    assert client.post("/api/v1/works/types", json={**names, "group_id": str(uuid4())}).status_code == 404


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
        type_id=category_id, code="graphic-design", name_en="Brand Design", name_ar="تصميم الهوية",
        group=GROUP, position=1, direct_selection=False,
    )
    service.update_type.return_value = updated if found else None
    app.dependency_overrides[get_work_service] = lambda: service
    principal = AuthenticatedPrincipal(uuid4(), role, frozenset(permissions)) if role else None
    app.dependency_overrides[get_optional_principal] = lambda: principal
    response = TestClient(app).patch(
        f"/api/v1/works/types/{category_id}",
        json={"name_en": " Brand   Design ", "name_ar": updated.name_ar, "group_id": str(GROUP.group_id)},
    )
    assert response.status_code == status
    if status in (200, 404):
        service.update_type.assert_awaited_once_with(
            category_id, UpdateWorkTypeRequest(name_en="Brand Design", name_ar=updated.name_ar, group_id=GROUP.group_id), False
        )
    else:
        service.update_type.assert_not_awaited()
    if status == 200:
        assert response.json() == updated.model_dump(mode="json")


@pytest.mark.parametrize(
    ("role", "permissions", "status"),
    [
        ("supervisor", ("work_types.edit",), 403),
        ("admin", ("work_types.edit",), 403),
        ("admin", ("work_type_groups.manage",), 201),
        ("system_administrator", ("system.manage",), 403),
        ("system_administrator", ("system.manage", "work_type_groups.manage"), 201),
    ],
)
def test_group_creation_requires_management_permission(role: str, permissions: tuple[str, ...], status: int) -> None:
    app = create_app()
    service = AsyncMock()
    service.save_type_group.return_value = GROUP
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        uuid4(), role, frozenset(permissions),
    )
    names = GROUP.model_dump(exclude={"group_id"})
    response = TestClient(app).post("/api/v1/works/types/groups", json=names)
    assert response.status_code == status
    assert service.save_type_group.await_count == (1 if status == 201 else 0)


def test_category_move_permission_is_forwarded_and_enforced() -> None:
    app = create_app()
    service = AsyncMock()
    app.dependency_overrides[get_work_service] = lambda: service
    permissions = {"work_types.edit"}
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        uuid4(), "admin", frozenset(permissions),
    )
    category_id = uuid4()
    data = UpdateWorkTypeRequest(name_en="Art", name_ar="فن", group_id=GROUP.group_id)
    service.update_type.side_effect = WorkTypeGroupPermissionError
    client = TestClient(app)
    url = f"/api/v1/works/types/{category_id}"
    assert client.patch(url, json=data.model_dump(mode="json")).status_code == 403
    service.update_type.assert_awaited_once_with(category_id, data, False)
    permissions.add("work_type_groups.manage")
    service.update_type.side_effect = None
    service.update_type.return_value = WorkTypeResponse(
        type_id=category_id, code=str(category_id), name_en=data.name_en, name_ar=data.name_ar,
        group=GROUP, position=1, direct_selection=False,
    )
    assert client.patch(url, json=data.model_dump(mode="json")).status_code == 200
    service.update_type.assert_awaited_with(category_id, data, True)


@pytest.mark.parametrize(("path", "method"), [
    ("/feed", "infinite_feed"),
    ("/works", "feed"),
    ("/works/search?query=flower", "search"),
])
def test_category_group_filter_reaches_each_listing(path: str, method: str) -> None:
    app = create_app()
    service = AsyncMock()
    listing = getattr(service, method)
    listing.return_value = {"items": []}
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: None
    group_id = uuid4()
    url = "/api/v1" + path + ("&" if "?" in path else "?") + "group_id="
    client = TestClient(app)
    assert client.get(url + "invalid").status_code == 422
    listing.assert_not_awaited()
    assert client.get(url + str(group_id)).status_code == 200
    assert listing.await_args.args[3] == f"group:{group_id}"
