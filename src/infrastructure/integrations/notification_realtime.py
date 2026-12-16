import asyncio
import json
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.config.settings import get_settings

logger = logging.getLogger(__name__)


async def publish_exhibitions_changed(session: AsyncSession, exhibition_id: UUID) -> None:
    """Tell eligible exhibition managers to refresh their pending badge."""
    await _publish_permission_update(session, "exhibitions.manage",
        {"type": "exhibitions.changed", "exhibition_id": str(exhibition_id)})


async def publish_reports_changed(session: AsyncSession) -> None:
    await _publish_permission_update(session, "reports.manage", {"type": "reports.changed"})


async def _publish_permission_update(session: AsyncSession, permission: str, event: dict[str, str]) -> None:
    endpoint = get_settings().websocket_management_endpoint
    if not endpoint:
        return
    connections = (await session.execute(text("""
        select distinct c.connection_id from websocket_connections c
        join user_accounts a on a.user_id=c.user_id
        where a.account_status='active' and a.is_active=true and a.email_verified_at is not null
        and exists(
            select 1 from user_roles r join role_permissions p on p.role_code=r.role_code
            where r.user_id=c.user_id and p.permission_code=:permission)
    """), {"permission": permission})).scalars().all()
    if not connections:
        return
    import boto3  # type: ignore[import-untyped]
    from botocore.exceptions import ClientError  # type: ignore[import-untyped]

    client = boto3.client("apigatewaymanagementapi", endpoint_url=endpoint)
    payload = json.dumps(event).encode()
    stale = []
    for connection in connections:
        try:
            await asyncio.to_thread(client.post_to_connection, ConnectionId=connection, Data=payload)
        except ClientError as error:
            if error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 410:
                stale.append(connection)
    if stale:
        await session.execute(text("delete from websocket_connections where connection_id=any(:ids)"), {"ids": stale})
        await session.commit()


async def publish_exhibition_updates(
    session: AsyncSession,
    exhibition_id: UUID,
    user_id: UUID | None = None,
    *,
    notification: bool = False,
    counts_changed: bool = True,
) -> None:
    # Called only after the decision + notification commit. Delivery cannot undo it.
    events = []
    if counts_changed:
        events.append("exhibition")
    if notification and user_id:
        events.append("notification")
    for kind in events:
        try:
            if kind == "notification" and user_id:
                await publish_notifications_changed(session, user_id)
            else:
                await publish_exhibitions_changed(session, exhibition_id)
        except Exception:
            await session.rollback()
            logger.exception("Exhibition live delivery failed (%s); saved state is unchanged", kind)


async def publish_notifications_changed(session: AsyncSession, user_id: UUID) -> None:
    endpoint = get_settings().websocket_management_endpoint
    if not endpoint:
        return
    connections = (
        (
            await session.execute(
                text(
                    "select connection_id from websocket_connections where user_id=:user_id"
                ),
                {"user_id": user_id},
            )
        )
        .scalars()
        .all()
    )
    if not connections:
        return
    import boto3  # type: ignore[import-untyped]
    from botocore.exceptions import ClientError  # type: ignore[import-untyped]

    client = boto3.client("apigatewaymanagementapi", endpoint_url=endpoint)
    stale: list[str] = []
    payload = json.dumps({"type": "notifications.changed"}).encode()
    for connection_id in connections:
        try:
            await asyncio.to_thread(
                client.post_to_connection, ConnectionId=connection_id, Data=payload
            )
        except ClientError as error:
            if error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 410:
                stale.append(connection_id)
    if stale:
        await session.execute(
            text("delete from websocket_connections where connection_id = any(:ids)"),
            {"ids": stale},
        )
        await session.commit()
