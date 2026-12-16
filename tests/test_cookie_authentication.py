from unittest.mock import AsyncMock, Mock, patch
from types import SimpleNamespace
from fastapi import HTTPException
from uuid import uuid4

import jwt
import pytest
from starlette.requests import Request

from src.infrastructure.config.settings import Settings
from src.interface.dependencies.authentication import get_optional_principal, get_optional_user


@pytest.mark.asyncio
async def test_access_cookie_authenticates_main_api_request() -> None:
    user_id = uuid4()
    secret = "a-long-test-jwt-secret-with-32-bytes-minimum"
    token = jwt.encode(
        {"sub": str(user_id), "type": "access", "ver": 2, "exp": 4102444800, "permissions": ["system.manage"], "iss": "inkfig-user-system"},
        secret,
        algorithm="HS256",
    )
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [(b"cookie", f"inkfig_access={token}".encode())],
        }
    )

    db = AsyncMock()
    rows = Mock()
    rows.first.return_value = SimpleNamespace(role_code="user", permissions=["works.like"])
    db.execute.return_value = rows
    with patch("src.interface.dependencies.authentication.get_session_factory") as factory:
        factory.return_value.return_value.__aenter__.return_value = db
        principal = await get_optional_principal(Settings(jwt_secret=secret), request)
        assert principal and principal.permissions == {"works.like"}
        result = await get_optional_user(principal)
        db.execute.assert_awaited_once()
        sql, params = db.execute.await_args.args
        assert params == {"uid": user_id, "version": 2}
        assert all(s in str(sql) for s in ("token_version", "is_active", "account_status = 'active'", "role_permissions"))
        rows.first.return_value = None
        with pytest.raises(HTTPException) as denied:
            await get_optional_principal(Settings(jwt_secret=secret), request)
        assert denied.value.status_code == 401

    assert result == user_id
