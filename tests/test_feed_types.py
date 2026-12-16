from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Table, create_engine, text
from sqlalchemy.orm import Session

from src.infrastructure.db.postgres.models.work import WorkTypeGroupModel, WorkTypeModel
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository
from src.interface.dependencies.works import get_work_service
from src.main import create_app


def test_public_feed_catalog_is_opt_in() -> None:
    app = create_app()
    service = AsyncMock()
    service.list_types.return_value = []
    app.dependency_overrides[get_work_service] = lambda: service
    client = TestClient(app)
    for suffix, feed_only in [("", False), ("?feed_only=true", True)]:
        response = client.get("/api/v1/works/types" + suffix)
        assert response.status_code == 200
        service.list_types.assert_awaited_with(feed_only=feed_only)


@pytest.mark.asyncio
async def test_feed_types_require_public_primary_or_secondary_usage() -> None:
    engine = create_engine("sqlite://")
    for model in (WorkTypeGroupModel, WorkTypeModel):
        table = model.__table__
        assert isinstance(table, Table)
        table.create(engine)
    with Session(engine) as db:
        db.execute(text("attach database ':memory:' as inkfig_internal"))
        db.execute(text("create table inkfig_internal.visible_works (type_id, secondary_type_id, owner_user_id, status)"))
        db.execute(text("create table user_accounts (user_id, account_status)"))
        db.execute(text("insert into user_accounts values (1, 'active'), (2, 'inactive')"))
        group = uuid4()
        db.add(WorkTypeGroupModel(group_id=group, name_en="Art", name_ar="Art", position=1))
        codes = ["first", "second", "empty", "hidden", "disabled-owner", "retired"]
        ids = {code: uuid4() for code in codes}
        for position, code in enumerate(codes):
            db.add(WorkTypeModel(type_id=ids[code], code=code, group_id=group, position=position,
                                 name_en=code, name_ar=code, is_active=code != "retired"))
        db.flush()
        db.execute(text("insert into inkfig_internal.visible_works values (:first, :second, 1, 'published'),"
                        "(:hidden, null, 1, 'hidden'), (:disabled, null, 2, 'published'),"
                        "(:retired, null, 1, 'published')"),
                   dict(first=ids["first"].hex, second=ids["second"].hex, hidden=ids["hidden"].hex,
                        disabled=ids["disabled-owner"].hex, retired=ids["retired"].hex))
        session = AsyncMock()
        session.execute.side_effect = db.execute
        repo = SqlAlchemyWorkRepository(session, MagicMock())
        assert [t.code for t in await repo.list_types(feed_only=True)] == ["first", "second"]
        session.execute.assert_awaited_once()
        assert [t.code for t in await repo.list_types()] == codes[:-1]
        db.execute(text("delete from inkfig_internal.visible_works where owner_user_id = 1"))
        assert await repo.list_types(feed_only=True) == []
