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
    db.executemany("insert into role_permissions values (?, 'works.upload')",
                   [(role,) for role in ("admin", "system_administrator", "supervisor", "user")])
    for file in ("20261217_058_restrict_staff_artwork_upload.sql", "20261217_060_owned_artwork_permissions.sql"):
        sql = (Path("migrations") / file).read_text().replace("public.", "")
        db.executescript(sql)
        db.executescript(sql)
    for role in ("admin", "system_administrator", "supervisor", "user"):
        codes = {row[0] for row in db.execute("select permission_code from role_permissions where role_code=?", (role,))}
        assert {"works.edit_own", "works.delete_own"} <= codes
        assert ("works.upload" in codes) == (role in {"supervisor", "user"})
    assert not db.execute("select 1 from role_permissions where role_code='viewer'").fetchone()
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
    if origin == "regular":
        results.append(True)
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
        owner, "supervisor" if granted else "user", frozenset({"works.edit_own"})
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
        actor, "admin", frozenset({grant})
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


@pytest.mark.parametrize(("state", "expected"), [
    ("pending", 204), ("approved", 409), ("rejected", 409), ("removed", 404),
    ("not_owner", 404), ("suspended", 409), ("no_participation", 403),
    ("unchanged_retry", 422), ("wrong_work_owner", 404), ("wrong_exhibition", 404),
])
def test_participant_edit_is_bound_to_current_pending_upload(state: str, expected: int) -> None:
    owner, work_id, exhibition, submission = uuid4(), uuid4(), uuid4(), uuid4()
    work = WorkModel(work_id=work_id, owner_user_id=uuid4() if state == "wrong_work_owner" else owner,
                     upload_exhibition_id=uuid4() if state == "wrong_exhibition" else exhibition,
                     title="Original", status="published", storage_path="unchanged")
    session = AsyncMock(spec=AsyncSession)
    previous = uuid4() if state == "unchanged_retry" else None
    result = Mock()
    result.mappings.return_value.first.return_value = {
        "status": state if state in ("approved", "rejected") else "pending",
        "previous_work": previous,
    }
    session.execute.return_value = result
    session.scalar.side_effect = [
        None if state in ("not_owner", "removed") else exhibition,
        owner, state == "suspended", state != "no_participation", work, True, 1, False,
    ]
    storage = Mock()
    service = WorkService(SqlAlchemyWorkRepository(session, storage), storage, "works")
    app = create_app()
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(
        owner, "user", frozenset({"works.edit_own", "exhibitions.participate"})
    )
    with TestClient(app) as client:
        response = client.patch(f"/api/v1/works/{work_id}?pending_submission_id={submission}",
                                json={"title": "Updated", "type_id": str(uuid4())})
    assert response.status_code == expected
    lookup, params = session.scalar.await_args_list[0].args
    assert params == {"work": work_id, "owner": owner, "submission": submission}
    assert "s.user_id=:owner and w.owner_user_id=:owner" in str(lookup)
    assert "for update of e" in str(lookup)
    if expected != 404 or state.startswith("wrong_"):
        assert "for update of s" in str(session.execute.await_args_list[0].args[0])
    if expected == 204:
        session.commit.assert_awaited_once()
        assert work.title == "Updated"
    else:
        session.commit.assert_not_awaited()
        if state != "unchanged_retry":
            assert work.title == "Original"
    assert work.storage_path == "unchanged"


@pytest.mark.parametrize("role", ["admin", "system_administrator"])
def test_admin_can_delete_owned_but_cannot_upload(role: str) -> None:
    actor, work_id = uuid4(), uuid4()
    permissions = {"works.delete_own", "works.edit_own", "works.edit_any"}
    if role == "system_administrator":
        permissions.add("system.manage")
    app = create_app()
    service = AsyncMock(spec=WorkService)
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(actor, role, frozenset(permissions))
    with TestClient(app) as client:
        assert client.post("/api/v1/works/uploads", json={}).status_code == 403
        assert client.post(f"/api/v1/works/{work_id}/publish").status_code == 403
        assert client.get(f"/api/v1/works/{work_id}/publication").status_code == 403
        assert client.delete(f"/api/v1/works/{work_id}").status_code == 204
    service.delete.assert_awaited_once_with(work_id, actor)
    service.prepare_upload.assert_not_awaited()


def test_upload_permission_alone_does_not_authorize_edit_or_delete() -> None:
    actor, work_id = uuid4(), uuid4()
    app = create_app()
    service = AsyncMock(spec=WorkService)
    app.dependency_overrides[get_work_service] = lambda: service
    app.dependency_overrides[get_optional_principal] = lambda: AuthenticatedPrincipal(actor, "user", frozenset({"works.upload"}))
    with TestClient(app) as client:
        assert client.patch(f"/api/v1/works/{work_id}", json={"title": "Edit", "type_id": str(uuid4())}).status_code == 403
        assert client.delete(f"/api/v1/works/{work_id}").status_code == 403
    service.update.assert_not_awaited()
    service.delete.assert_not_awaited()
