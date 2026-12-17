from dataclasses import dataclass
from typing import Annotated, Callable, Awaitable
from uuid import UUID

import jwt
from fastapi import Depends, Header, HTTPException, Request

from src.infrastructure.db.postgres.session import get_session_factory
from src.infrastructure.repositories.session_access import current_access
from src.infrastructure.config.settings import Settings, get_settings


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    user_id: UUID
    role: str
    permissions: frozenset[str]


async def get_optional_principal(
    settings: Annotated[Settings, Depends(get_settings)],
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedPrincipal | None:
    token = request.cookies.get(settings.access_cookie_name)
    if token is None and authorization:
        try:
            scheme, token = authorization.split(" ", 1)
            if scheme.lower() != "bearer":
                raise ValueError
        except ValueError as error:
            raise HTTPException(
                status_code=401, detail="Invalid access token."
            ) from error
    if not token:
        return None
    try:
        claims = jwt.decode(
            token, settings.jwt_secret, algorithms=["HS256"], issuer=settings.jwt_issuer,
            options={"require": ["exp", "sub", "type", "ver"]},
        )
        if claims["type"] != "access" or type(claims["ver"]) is not int:
            raise ValueError
        user_id = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError) as error:
        raise HTTPException(401, "Invalid or expired access token.") from error

    # Close the read transaction before upload services open their own transactions.
    async with get_session_factory()() as session:
        access = await current_access(session, user_id, claims["ver"])
    if access is None:
        raise HTTPException(401, "This session has ended.")
    role, permissions = access
    return AuthenticatedPrincipal(user_id, role, permissions)


async def get_optional_user(
    principal: Annotated[AuthenticatedPrincipal | None, Depends(get_optional_principal)],
) -> UUID | None:
    return None if principal is None else principal.user_id


def require_permission(permission: str) -> Callable[..., Awaitable[UUID]]:
    return require_explicit_permission(permission, "system.manage")


def require_explicit_permission(*permissions: str) -> Callable[..., Awaitable[UUID]]:
    """Require at least one current grant. An administration role alone does not qualify."""

    async def dependency(principal: Annotated[AuthenticatedPrincipal | None, Depends(get_optional_principal)]) -> UUID:
        if principal is None:
            raise HTTPException(status_code=401, detail="Authentication is required.")
        if principal.permissions.isdisjoint(permissions):
            raise HTTPException(status_code=403, detail="You do not have permission to perform this action.")
        return principal.user_id
    return dependency


async def get_current_user(principal: Annotated[AuthenticatedPrincipal | None, Depends(get_optional_principal)]) -> UUID:
    if principal is None:
        raise HTTPException(status_code=401, detail="Authentication is required.")
    return principal.user_id
