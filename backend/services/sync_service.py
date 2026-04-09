import logging
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from backend.database import AsyncSessionLocal
from backend.models import Ticket, StatusLog, SyncCursor, Setting
from backend.services import slack_client as sc

logger = logging.getLogger(__name__)

_last_sync_status: dict = {"last_synced_at": None, "error": None}


def get_sync_status() -> dict:
    return _last_sync_status


async def _get_setting(session, key: str) -> str | None:
    result = await session.execute(select(Setting).where(Setting.key == key))
    setting = result.scalar_one_or_none()
    return setting.value if setting else None


async def sync_all_channels() -> None:
    global _last_sync_status
    try:
        async with AsyncSessionLocal() as session:
            token = await _get_setting(session, "slack_token")
            if not token:
                _last_sync_status = {"last_synced_at": None, "error": "Slack token não configurado"}
                return

            cursors_result = await session.execute(select(SyncCursor))
            cursors = cursors_result.scalars().all()

            for cursor in cursors:
                try:
                    await _sync_channel(session, token, cursor)
                except Exception as e:
                    logger.error("Erro ao sincronizar canal " + cursor.channel_id + ": " + str(e))

            await session.commit()

        _last_sync_status = {"last_synced_at": datetime.now(timezone.utc), "error": None}
    except Exception as e:
        logger.error("Erro na sincronização: " + str(e))
        _last_sync_status = {"last_synced_at": None, "error": str(e)}


async def _sync_channel(session, token: str, cursor: SyncCursor) -> None:
    messages = await sc.fetch_history(token, cursor.channel_id, cursor.last_synced_ts)

    root_messages = [
        m for m in messages
        if not m.get("subtype") and m.get("thread_ts", m["ts"]) == m["ts"]
    ]

    latest_ts = cursor.last_synced_ts
    for msg in root_messages:
        ts = msg["ts"]
        user_id = msg.get("user", "")
        user_info = await sc.get_user_info(token, user_id) if user_id else {"name": "Desconhecido", "avatar": ""}
        permalink = await sc.get_permalink(token, cursor.channel_id, ts)

        stmt = sqlite_insert(Ticket).values(
            slack_channel_id=cursor.channel_id,
            slack_channel_name=cursor.channel_name,
            slack_message_ts=ts,
            slack_thread_ts=ts,
            author_name=user_info["name"],
            author_avatar=user_info["avatar"],
            message_text=msg.get("text", ""),
            channel_permalink=permalink,
            status="aberto",
            has_new_activity=False,
            last_reply_ts=None,
            created_at=datetime.fromtimestamp(float(ts), tz=timezone.utc),
            updated_at=datetime.fromtimestamp(float(ts), tz=timezone.utc),
        ).on_conflict_do_nothing(index_elements=["slack_channel_id", "slack_message_ts"])

        result = await session.execute(stmt)

        if result.rowcount and result.rowcount > 0:
            ticket_result = await session.execute(
                select(Ticket).where(
                    Ticket.slack_channel_id == cursor.channel_id,
                    Ticket.slack_message_ts == ts,
                )
            )
            ticket = ticket_result.scalar_one_or_none()
            if ticket:
                session.add(StatusLog(
                    ticket_id=ticket.id,
                    event_type="abertura",
                    from_status=None,
                    to_status="aberto",
                    changed_by="sistema",
                    response_sent=False,
                    timestamp=datetime.fromtimestamp(float(ts), tz=timezone.utc),
                ))

        if latest_ts is None or float(ts) > float(latest_ts):
            latest_ts = ts

    cursor.last_synced_ts = latest_ts
    cursor.last_synced_at = datetime.now(timezone.utc)

    # ── Check thread activity for existing open tickets ───────────────────
    existing_result = await session.execute(
        select(Ticket).where(
            Ticket.slack_channel_id == cursor.channel_id,
            Ticket.status.notin_(["finalizado", "descartado"]),
        )
    )
    existing_tickets = existing_result.scalars().all()

    for ticket in existing_tickets:
        try:
            replies = await sc.fetch_thread_replies(token, cursor.channel_id, ticket.slack_thread_ts)
            reply_tss = [m["ts"] for m in replies if m["ts"] != ticket.slack_thread_ts]
            if reply_tss:
                latest_reply = max(reply_tss, key=float)
                if ticket.last_reply_ts is None or float(latest_reply) > float(ticket.last_reply_ts):
                    ticket.has_new_activity = True
                    ticket.last_reply_ts = latest_reply
        except Exception as e:
            logger.warning("Erro ao verificar thread " + ticket.slack_thread_ts + ": " + str(e))
