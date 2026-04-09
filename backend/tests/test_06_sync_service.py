"""
Test 6: Sync Service — message filtering and deduplication
Category: Service logic / External integrations
Rules tested:
  - Rule 4.5: only root messages (thread_ts == ts) create tickets
  - Rule 4.5: messages with subtype (bot/system) are filtered out
  - Rule 4.4: duplicate messages (same channel_id + message_ts) are ignored
  - Rule 4.4: sync cursor updated to latest ts after sync
  - Rule 10: sync without token sets error status, does not crash
"""
import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime
from sqlalchemy import select

from backend.models import Ticket, SyncCursor, Setting
from backend.services import sync_service


def make_message(ts: str, subtype=None, thread_ts=None):
    """Helper to build a fake Slack message dict."""
    msg = {
        "ts": ts,
        "text": f"Message at {ts}",
        "user": "U001",
    }
    if subtype:
        msg["subtype"] = subtype
    if thread_ts:
        msg["thread_ts"] = thread_ts
    return msg


@pytest.fixture
def fake_user_info():
    return {"name": "N1 Alice", "avatar": "https://example.com/avatar.jpg"}


@pytest.fixture
def fake_permalink():
    return "https://workspace.slack.com/archives/C001/p1234567890000100"


# ── Rule 4.5: only root messages create tickets ───────────────────────────
@pytest.mark.asyncio
async def test_only_root_messages_create_tickets(db_session, fake_user_info, fake_permalink):
    """Messages that are replies in a thread (thread_ts != ts) must be skipped."""
    root_ts = "1234567890.000100"
    reply_ts = "1234567890.000200"

    messages = [
        make_message(root_ts),                               # root — should create ticket
        make_message(reply_ts, thread_ts=root_ts),           # reply — must be skipped
    ]

    cursor = SyncCursor(
        channel_id="C001",
        channel_name="suporte",
        last_synced_ts=None,
        last_synced_at=None,
    )
    db_session.add(cursor)
    await db_session.commit()
    await db_session.refresh(cursor)

    with patch("backend.services.sync_service.sc.fetch_history", new_callable=AsyncMock, return_value=messages), \
         patch("backend.services.sync_service.sc.get_user_info", new_callable=AsyncMock, return_value=fake_user_info), \
         patch("backend.services.sync_service.sc.get_permalink", new_callable=AsyncMock, return_value=fake_permalink):
        await sync_service._sync_channel(db_session, "xoxp-fake", cursor)
        await db_session.commit()

    result = await db_session.execute(select(Ticket).where(Ticket.slack_channel_id == "C001"))
    tickets = result.scalars().all()
    assert len(tickets) == 1
    assert tickets[0].slack_message_ts == root_ts


# ── Rule 4.5: bot/system messages (subtype != null) are filtered ──────────
@pytest.mark.asyncio
async def test_bot_messages_are_filtered(db_session, fake_user_info, fake_permalink):
    messages = [
        make_message("1234567890.000300"),                          # human root
        make_message("1234567890.000400", subtype="bot_message"),   # bot — skip
        make_message("1234567890.000500", subtype="channel_join"),  # system — skip
    ]

    cursor = SyncCursor(
        channel_id="C002",
        channel_name="incidents",
        last_synced_ts=None,
        last_synced_at=None,
    )
    db_session.add(cursor)
    await db_session.commit()
    await db_session.refresh(cursor)

    with patch("backend.services.sync_service.sc.fetch_history", new_callable=AsyncMock, return_value=messages), \
         patch("backend.services.sync_service.sc.get_user_info", new_callable=AsyncMock, return_value=fake_user_info), \
         patch("backend.services.sync_service.sc.get_permalink", new_callable=AsyncMock, return_value=fake_permalink):
        await sync_service._sync_channel(db_session, "xoxp-fake", cursor)
        await db_session.commit()

    result = await db_session.execute(select(Ticket).where(Ticket.slack_channel_id == "C002"))
    tickets = result.scalars().all()
    assert len(tickets) == 1
    assert tickets[0].slack_message_ts == "1234567890.000300"


# ── Rule 4.4: duplicate messages are skipped (on_conflict_do_nothing) ─────
@pytest.mark.asyncio
async def test_duplicate_messages_not_created_twice(db_session, fake_user_info, fake_permalink):
    ts = "1234567890.000600"
    messages = [make_message(ts)]

    cursor = SyncCursor(
        channel_id="C003",
        channel_name="bugs",
        last_synced_ts=None,
        last_synced_at=None,
    )
    db_session.add(cursor)
    await db_session.commit()
    await db_session.refresh(cursor)

    with patch("backend.services.sync_service.sc.fetch_history", new_callable=AsyncMock, return_value=messages), \
         patch("backend.services.sync_service.sc.get_user_info", new_callable=AsyncMock, return_value=fake_user_info), \
         patch("backend.services.sync_service.sc.get_permalink", new_callable=AsyncMock, return_value=fake_permalink):
        # Sync once
        await sync_service._sync_channel(db_session, "xoxp-fake", cursor)
        await db_session.commit()
        # Sync again with same message
        await sync_service._sync_channel(db_session, "xoxp-fake", cursor)
        await db_session.commit()

    result = await db_session.execute(select(Ticket).where(Ticket.slack_channel_id == "C003"))
    tickets = result.scalars().all()
    assert len(tickets) == 1  # still only one


# ── Rule 4.4: cursor updated to latest ts after sync ─────────────────────
@pytest.mark.asyncio
async def test_cursor_updated_to_latest_ts(db_session, fake_user_info, fake_permalink):
    messages = [
        make_message("1234567890.000700"),
        make_message("1234567890.000900"),  # newer
        make_message("1234567890.000800"),
    ]

    cursor = SyncCursor(
        channel_id="C004",
        channel_name="general",
        last_synced_ts=None,
        last_synced_at=None,
    )
    db_session.add(cursor)
    await db_session.commit()
    await db_session.refresh(cursor)

    with patch("backend.services.sync_service.sc.fetch_history", new_callable=AsyncMock, return_value=messages), \
         patch("backend.services.sync_service.sc.get_user_info", new_callable=AsyncMock, return_value=fake_user_info), \
         patch("backend.services.sync_service.sc.get_permalink", new_callable=AsyncMock, return_value=fake_permalink):
        await sync_service._sync_channel(db_session, "xoxp-fake", cursor)
        await db_session.commit()

    # Cursor must point to the newest message
    assert cursor.last_synced_ts == "1234567890.000900"
    assert cursor.last_synced_at is not None


# ── Rule 10: sync without token sets error in status ─────────────────────
@pytest.mark.asyncio
async def test_sync_without_token_sets_error_status():
    """sync_all_channels should not crash but record the error."""
    # Ensure no token in the global AsyncSessionLocal (it uses its own session)
    # We just call sync_all_channels with a fresh in-memory session via mocking
    with patch("backend.services.sync_service.AsyncSessionLocal") as mock_session_maker:
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        # Simulate _get_setting returning None (no token)
        mock_session.execute = AsyncMock(return_value=AsyncMock(scalar_one_or_none=lambda: None))
        mock_session_maker.return_value = mock_session

        with patch("backend.services.sync_service._get_setting", return_value=None):
            await sync_service.sync_all_channels()

    status = sync_service.get_sync_status()
    assert status["error"] is not None
    assert "token" in status["error"].lower()
