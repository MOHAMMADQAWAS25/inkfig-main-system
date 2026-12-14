import sqlite3
from pathlib import Path
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.services.work_service import WorkService
from src.infrastructure.db.postgres.models.work import WorkModel
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository
from src.interface.dependencies.authentication import AuthenticatedPrincipal, get_optional_principal
from src.interface.dependencies.works import get_work_service
from src.main import create_app


def test_edit_grants_are_owner_role_defaults_and_idempotent() -> None:
    db = sqlite3.connect(":memory:")
    db.executescript("""
        create table permissions(code text primary key, description text);
        create table role_permissions(role_code text, permission_code text,
            primary key(role_code, permission_code));
    """)
    sql = Path("migrations/20261214_044_exhibition_work_edit_permission.sql").read_text().replace("public.", "")
    db.executescript(sql)
    db.executescript(sql)
    assert set(db.execute("select role_code, permission_code from role_permissions")) == {
        (role, "exhibition_works.edit") for role in ("supervisor", "admin", "system_administrator")
    }
    grants = Path("migrations/20261215_048_staff_artwork_edits.sql").read_text().replace("public.", "")
    db.executescript(grants)
    db.executescript(grants)
    assert set(db.execute("select role_code, permission_code from role_permissions where permission_code like '%.edit_any'")) == {
        ("admin", "works.edit_any"), ("system_administrator", "works.edit_any"),
        ("admin", "exhibition_works.edit_any"), ("system_administrator", "exhibition_works.edit_any"),
        ("supervisor", "exhibition_works.edit_any"),
    }
    db.close()


@pytest.mark.parametrize("origin,granted,expected", [
    ("regular", False, 204),
    ("upload", False, 403),
    ("upload", True, 204),
    ("legacy", False, 403),
    ("legacy", True, 204),
    ("other_owner", True, 404),
])
def test_owner_edit_route(origin: str, granted: bool, expected: int) -> None:
    owner, work_id, category = uuid4(), uuid4(), uuid4()
    work = WorkModel(work_id=work_id, owner_user_id=owner, title="Original",
                     upload_exhibition_id=uuid4() if origin == "upload" else None)
    session = AsyncMock(spec=AsyncSession)
    results: list[object] = [None if origin == "other_owner" else work]
    if origin in ("legacy", "regular"):
        results.append(origin == "legacy")
    if origin in ("upload", "legacy"):
        results.append(granted)
    if expected == 204:
        results.append(1)
    session.scalar.side_effect = results
    storage = Mock()
    service = WorkService(SqlAlchemyWorkRepository(session, storage), storage, "works")
    app = create_app()
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        owner, "supervisor" if granted else "user", frozenset({"works.upload"})
    )
    with TestClient(app) as client:
        response = client.patch(f"/api/v1/works/{work_id}", json={"title": "Updated", "type_id": str(category)})
    assert response.status_code == expected
    selection = str(session.scalar.await_args_list[0].args[0])
    assert "works.work_id =" in selection and "works.status =" in selection and "FOR UPDATE" in selection
    if origin in ("upload", "legacy"):
        assert any(len(call.args) == 2 and call.args[1] == {"user": owner, "permission": "exhibition_works.edit"}
                   for call in session.scalar.await_args_list)
    if expected == 204:
        assert work.title == "Updated"
        session.commit.assert_awaited_once()
    else:
        assert work.title == "Original"
        session.execute.assert_not_awaited()
        session.commit.assert_not_awaited()


@pytest.mark.parametrize("origin,grant,eligible,expected", [
    ("regular", "works.edit_any", True, 204),
    ("regular", "exhibition_works.edit_any", True, 404),
    ("regular", "works.edit_any", False, 404),
    ("upload", "exhibition_works.edit_any", True, 204),
    ("upload", "works.edit_any", True, 404),
    ("legacy", "works.edit_any", True, 404),
    ("legacy", "exhibition_works.edit_any", True, 204),
    ("legacy", "exhibition_works.edit_any", False, 404),
    ("upload", "exhibition_works.edit", True, 404),
])
def test_staff_metadata_scope(origin: str, grant: str, eligible: bool, expected: int) -> None:
    actor, owner, work_id, category = uuid4(), uuid4(), uuid4(), uuid4()
    work = WorkModel(work_id=work_id, owner_user_id=owner, title="Original", status="published",
                     storage_path="unchanged", upload_exhibition_id=uuid4() if origin == "upload" else None)
    session = AsyncMock(spec=AsyncSession)

    async def scalar(statement: object, params: dict[str, object] | None = None) -> object:
        sql = str(statement)
        if "FOR UPDATE" in sql and "works.work_id" in sql:
            return work
        if "exhibition_submission_history" in sql:
            return origin == "legacy"
        if "role_permissions" in sql:
            assert "is_active=true" in sql and "email_verified_at is not null" in sql
            return params == {"user": actor, "permission": grant}
        if "regular_work_ids" in sql or "exhibition_submissions" in sql:
            assert ("regular_work_ids" in sql) == (origin == "regular")
            if origin != "regular":
                assert "s.status in ('pending','approved')" in sql
            return eligible
        assert "count(" in sql
        return 1

    session.scalar.side_effect = scalar
    storage = Mock()
    service = WorkService(SqlAlchemyWorkRepository(session, storage), storage, "works")
    app = create_app()
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        actor, "admin", frozenset({"works.upload", "works.edit_any", "exhibition_works.edit_any"})
    )
    with TestClient(app) as client:
        response = client.patch(f"/api/v1/works/{work_id}", json={"title": "Updated", "type_id": str(category)})
    assert response.status_code == expected
    assert (work.owner_user_id, work.status, work.storage_path) == (owner, "published", "unchanged")
    if expected == 204:
        assert work.title == "Updated" and work.type_id == category
        session.commit.assert_awaited_once()
    else:
        assert work.title == "Original"
        session.execute.assert_not_awaited()
        session.commit.assert_not_awaited()
