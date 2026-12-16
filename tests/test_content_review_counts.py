from contextlib import nullcontext
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository


@pytest.mark.asyncio
async def test_review_totals_match_public_lists_even_after_removal() -> None:
    with create_engine("sqlite://").begin() as db:
        db.exec_driver_sql("attach database ':memory:' as public")
        db.exec_driver_sql("attach database ':memory:' as inkfig_internal")
        db.exec_driver_sql("create table public.work_content_reviews (work_id, scope, status)")
        db.exec_driver_sql("create table inkfig_internal.regular_work_ids (work_id)")

        session = MagicMock(spec=AsyncSession)
        session.begin.return_value = nullcontext()
        session.execute.side_effect = lambda statement: db.execute(statement)
        repo = SqlAlchemyWorkRepository(session, MagicMock())
        assert (await repo.count_content_reviews()).model_dump() == {
            "pending_count": 0, "approved_count": 0, "rejected_count": 0,
        }

        db.exec_driver_sql("insert into inkfig_internal.regular_work_ids values (1)")
        db.exec_driver_sql("""insert into public.work_content_reviews values
            (1,'public','approved'), (2,'public','approved'), (3,'public','rejected'),
            (4,'public','pending'), (5,'public','pending'), (6,'exhibition','pending'),
            (7,'exhibition','rejected'), (8,'exhibition','approved')""")
        assert (await repo.count_content_reviews()).model_dump() == {
            "pending_count": 2, "approved_count": 1, "rejected_count": 1,
        }
        db.exec_driver_sql("delete from inkfig_internal.regular_work_ids")
        assert (await repo.count_content_reviews()).approved_count == 0
