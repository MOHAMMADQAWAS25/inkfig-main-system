from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.pool import AsyncAdaptedQueuePool, NullPool

from src.infrastructure.db.postgres import session


@pytest.mark.parametrize("lambda_runtime", [True, False])
def test_database_connections_are_not_retained_between_lambda_invocations(
    monkeypatch: pytest.MonkeyPatch, lambda_runtime: bool,
) -> None:
    if lambda_runtime:
        monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "inkfig-test")
    else:
        monkeypatch.delenv("AWS_LAMBDA_FUNCTION_NAME", raising=False)
    monkeypatch.setattr(
        session, "get_settings",
        lambda: SimpleNamespace(database_url="postgresql+asyncpg://localhost/inkfig"),
    )
    session.get_session_factory.cache_clear()
    try:
        factory = session.get_session_factory()
        assert session.get_session_factory() is factory
        engine = factory.kw["bind"]
        assert isinstance(engine, AsyncEngine)
        if lambda_runtime:
            assert isinstance(engine.pool, NullPool)
        else:
            assert isinstance(engine.pool, AsyncAdaptedQueuePool)
    finally:
        session.get_session_factory.cache_clear()
