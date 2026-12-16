from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def current_access(
    session: AsyncSession, user_id: UUID, version: int
) -> tuple[str, frozenset[str]] | None:
    """One indexed lookup. Never use permissions cached in an access token."""
    row = (await session.execute(text("""
        SELECT r.role_code, ARRAY(
            SELECT p.permission_code FROM public.role_permissions p
            WHERE p.role_code = r.role_code
        ) AS permissions
        FROM public.user_accounts a
        JOIN public.user_roles r ON r.user_id = a.user_id
        WHERE a.user_id = :uid AND a.is_active AND a.account_status = 'active'
          AND a.email_verified_at IS NOT NULL AND a.token_version = :version
    """), {"uid": user_id, "version": version})).first()
    if row is None:
        return None
    return row.role_code, frozenset(row.permissions)
