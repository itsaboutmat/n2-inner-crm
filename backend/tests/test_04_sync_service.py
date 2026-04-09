"""
Phase 3 — Test 4: Sync Service Logic
Verifies: message filtering (root-only, human-only), deduplication, cursor update.
Uses mocked Slack client and patches AsyncSessionLocal so sync uses the test DB.
"""
import pytest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch
from sqlalchemy import select

from backend.models import Ticket, StatusLog, Setting, SyncCursor
from backend.services import sync_service


def _make_session_factory(db_session):
    """Return a mock that acts as an async context manager yielding db_session."""
    @asynccontextmanager
    async def _factory():
        yield db_session

    class _MockFactory:
        def __call__(self):
            return _factory()

    return _MockFactory()


async def _seed_token(db_session):
    db_session.add(Setting(key="slack_token", value="xoxp-fake"))
    await db_session.flush()


async def _seed_channel(db_session, channel_id="C001", channel_name="geral"):
    db_session.add(SyncCursor(
        channel_id=channel_id,
        channel_name=channel_name,
        last_synced_ts=None,
        last_synced_at=None,
    ))
    await db_session.flush()


@pytest.mark.asyncio
async def test_sync_skips_without_token(db_session):
    """Sync without a token sets an error status and creates no tickets."""
    await _seed_channel(db_session)
    await db_session.commit()

    factory = _make_session_factory(db_session)
    with patch("backend.services.sync_service.AsyncSessionLocal", factory):
        await sync_service.sync_all_channels()

    status = sync_service.get_sync_status()
    assert status["error"] is not None
    assert "token" in status["error"].lower()

    result = await db_session.execute(select(Ticket))
    assert result.scalars().all() == []


@pytest.mark.asyncio
async def test_sync_filters_out_thread_replies(db_session):
    """Thread replies (thread_ts != ts) must not become tickets."""
    await _seed_token(db_session)
    await _seed_channel(db_session)
    await db_session.commit()

    root_ts = "1234567890.000100"
    reply_ts = "1234567890.000200"
    fake_messages = [
        {"ts": root_ts, "thread_ts": root_ts, "text": "Root", "user": "U001"},
        {"ts": reply_ts, "thread_ts": root_ts, "text": "Reply", "user": "U002"},
    ]

    factory = _make_session_factory(db_session)
    with patch("backend.services.sync_service.AsyncSessionLocal", factory), \
         patch("backend.services.sync_service.sc.fetch_history", new=AsyncMock(return_value=fake_messages)), \
         patch("backend.services.sync_service.sc.get_user_info", new=AsyncMock(return_value={"name": "Alice", "avatar": ""})), \
         patch("backend.services.sync_service.sc.get_permalink", new=AsyncMock(return_value="")):
        await sync_service.sync_all_channels()

    result = await db_session.execute(select(Ticket))
    tickets = result.scalars().all()
    assert len(tickets) == 1
    assert tickets[0].slack_message_ts == root_ts


@pytest.mark.asyncio
async def test_sync_filters_out_bot_messages(db_session):
    """Messages with any subtype (bot, system events) must not become tickets."""
    await _seed_token(db_session)
    await _seed_channel(db_session)
    await db_session.commit()

    human_ts = "1234567890.000300"
    fake_messages = [
        {"ts": human_ts, "thread_ts": human_ts, "text": "Human msg", "user": "U001"},
        {"ts": "1234567890.000400", "thread_ts": "1234567890.000400", "text": "Bot", "user": "B001", "subtype": "bot_message"},
    ]

    factory = _make_session_factory(db_session)
    with patch("backend.services.sync_service.AsyncSessionLocal", factory), \
         patch("backend.services.sync_service.sc.fetch_history", new=AsyncMock(return_value=fake_messages)), \
         patch("backend.services.sync_service.sc.get_user_info", new=AsyncMock(return_value={"name": "Alice", "avatar": ""})), \
         patch("backend.services.sync_service.sc.get_permalink", new=AsyncMock(return_value="")):
        await sync_service.sync_all_channels()

    result = await db_session.execute(select(Ticket))
    tickets = result.scalars().all()
    assert len(tickets) == 1
    assert tickets[0].slack_message_ts == human_ts


@pytest.mark.asyncio
async def test_sync_deduplication(db_session):
    """Running sync twice on the same message produces exactly one ticket."""
    await _seed_token(db_session)
    await _seed_channel(db_session)
    await db_session.commit()

    ts = "1234567890.000500"
    fake_messages = [{"ts": ts, "thread_ts": ts, "text": "Hello", "user": "U001"}]

    factory = _make_session_factory(db_session)
    with patch("backend.services.sync_service.AsyncSessionLocal", factory), \
         patch("backend.services.sync_service.sc.fetch_history", new=AsyncMock(return_value=fake_messages)), \
         patch("backend.services.sync_service.sc.get_user_info", new=AsyncMock(return_value={"name": "Alice", "avatar": ""})), \
         patch("backend.services.sync_service.sc.get_permalink", new=AsyncMock(return_value="")):
        await sync_service.sync_all_channels()
        await sync_service.sync_all_channels()

    result = await db_session.execute(select(Ticket))
    tickets = result.scalars().all()
    assert len(tickets) == 1


@pytest.mark.asyncio
async def test_sync_updates_cursor(db_session):
    """After sync, SyncCursor.last_synced_ts reflects the newest message timestamp."""
    await _seed_token(db_session)
    await _seed_channel(db_session, "C002", "cs")
    await db_session.commit()

    ts1 = "1000000000.000100"
    ts2 = "1000000001.000100"
    fake_messages = [
        {"ts": ts1, "thread_ts": ts1, "text": "First", "user": "U001"},
        {"ts": ts2, "thread_ts": ts2, "text": "Second", "user": "U001"},
    ]

    factory = _make_session_factory(db_session)
    with patch("backend.services.sync_service.AsyncSessionLocal", factory), \
         patch("backend.services.sync_service.sc.fetch_history", new=AsyncMock(return_value=fake_messages)), \
         patch("backend.services.sync_service.sc.get_user_info", new=AsyncMock(return_value={"name": "Alice", "avatar": ""})), \
         patch("backend.services.sync_service.sc.get_permalink", new=AsyncMock(return_value="")):
        await sync_service.sync_all_channels()

    db_session.expire_all()
    result = await db_session.execute(select(SyncCursor).where(SyncCursor.channel_id == "C002"))
    cursor = result.scalar_one()
    assert cursor.last_synced_ts == ts2
    assert cursor.last_synced_at is not None


@pytest.mark.asyncio
async def test_sync_creates_opening_log_for_new_tickets(db_session):
    """Each new ticket created during sync gets an opening StatusLog entry."""
    await _seed_token(db_session)
    await _seed_channel(db_session, "C003", "support")
    await db_session.commit()

    ts = "2000000000.000100"
    fake_messages = [{"ts": ts, "thread_ts": ts, "text": "New issue", "user": "U999"}]

    factory = _make_session_factory(db_session)
    with patch("backend.services.sync_service.AsyncSessionLocal", factory), \
         patch("backend.services.sync_service.sc.fetch_history", new=AsyncMock(return_value=fake_messages)), \
         patch("backend.services.sync_service.sc.get_user_info", new=AsyncMock(return_value={"name": "Bob", "avatar": ""})), \
         patch("backend.services.sync_service.sc.get_permalink", new=AsyncMock(return_value="")):
        await sync_service.sync_all_channels()

    db_session.expire_all()
    ticket_result = await db_session.execute(select(Ticket).where(Ticket.slack_message_ts == ts))
    ticket = ticket_result.scalar_one()

    log_result = await db_session.execute(select(StatusLog).where(StatusLog.ticket_id == ticket.id))
    logs = log_result.scalars().all()
    assert len(logs) == 1
    assert logs[0].event_type == "abertura"
    assert logs[0].changed_by == "sistema"
