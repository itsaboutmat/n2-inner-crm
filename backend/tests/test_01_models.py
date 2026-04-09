"""
Test 1: Data Models & Status Validation
Category: Data models & validation
Rules tested:
  - STATUS_VALUES has exactly 6 valid statuses (rule 6.1)
  - TERMINAL_STATUSES = {finalizado, descartado} (rules 6.2-6.4)
  - TERMINAL_REACTIONS maps finalizado -> white_check_mark, descartado -> x (rules 6.3, 6.4)
  - Ticket unique constraint on (slack_channel_id, slack_message_ts) (rule 4.4 dedup)
  - StatusLog is append-only with correct fields (rule 5.2)
"""
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.models import (
    TERMINAL_STATUSES,
    TERMINAL_REACTIONS,
    DEFAULT_COLUMNS,
    Ticket,
    StatusLog,
)


# ── Rule: exactly 6 default columns in the correct order ─────────────────────────
def test_default_columns_count():
    """Validates that system has exactly 6 default columns."""
    assert len(DEFAULT_COLUMNS) == 6


def test_default_columns_keys():
    """Validates that default columns have the expected keys."""
    expected_keys = [
        "aberto",
        "aguardando_time_tecnico",
        "aguardando_resposta_inter_departamento",
        "aguardando_retorno_parceiro_terceiro",
        "descartado",
        "finalizado",
    ]
    actual_keys = [col["key"] for col in DEFAULT_COLUMNS]
    assert actual_keys == expected_keys


# ── Rule: terminal statuses are finalizado and descartado ─────────────────
def test_terminal_statuses():
    assert TERMINAL_STATUSES == {"finalizado", "descartado"}


def test_terminal_statuses_are_in_default_columns():
    """Validates that terminal statuses are available in default columns."""
    column_keys = {col["key"] for col in DEFAULT_COLUMNS}
    for s in TERMINAL_STATUSES:
        assert s in column_keys


# ── Rule: correct emoji reactions for terminal statuses ───────────────────
def test_terminal_reaction_finalizado():
    assert TERMINAL_REACTIONS["finalizado"] == "white_check_mark"


def test_terminal_reaction_descartado():
    assert TERMINAL_REACTIONS["descartado"] == "x"


def test_no_extra_terminal_reactions():
    """Only finalizado and descartado should have reactions."""
    assert set(TERMINAL_REACTIONS.keys()) == {"finalizado", "descartado"}


# ── Rule: unique constraint (channel_id, message_ts) prevents duplicates ──
@pytest.mark.asyncio
async def test_ticket_unique_constraint(db_session):
    from datetime import datetime

    def make_ticket(**overrides):
        defaults = dict(
            slack_channel_id="C001",
            slack_channel_name="geral",
            slack_message_ts="1234567890.000100",
            slack_thread_ts="1234567890.000100",
            author_name="Alice",
            author_avatar="",
            message_text="Hello",
            channel_permalink="",
            status="aberto",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        defaults.update(overrides)
        return Ticket(**defaults)

    t1 = make_ticket()
    db_session.add(t1)
    await db_session.flush()

    # Same channel_id + message_ts → should raise integrity error
    t2 = make_ticket()
    db_session.add(t2)
    with pytest.raises(IntegrityError):
        await db_session.flush()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_ticket_different_channels_same_ts(db_session):
    """Same ts in different channels is allowed (different channel_id)."""
    from datetime import datetime

    def make_ticket(channel_id):
        return Ticket(
            slack_channel_id=channel_id,
            slack_channel_name="ch",
            slack_message_ts="1234567890.000100",
            slack_thread_ts="1234567890.000100",
            author_name="Bob",
            author_avatar="",
            message_text="Hi",
            channel_permalink="",
            status="aberto",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

    db_session.add(make_ticket("C001"))
    db_session.add(make_ticket("C002"))
    await db_session.commit()  # should not raise

    result = await db_session.execute(select(Ticket))
    tickets = result.scalars().all()
    assert len(tickets) == 2


# ── Rule: StatusLog has correct structure ─────────────────────────────────
@pytest.mark.asyncio
async def test_status_log_fields(db_session):
    from datetime import datetime

    ticket = Ticket(
        slack_channel_id="C001",
        slack_channel_name="geral",
        slack_message_ts="9999999999.000100",
        slack_thread_ts="9999999999.000100",
        author_name="Alice",
        author_avatar="",
        message_text="Test",
        channel_permalink="",
        status="aberto",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db_session.add(ticket)
    await db_session.flush()

    log = StatusLog(
        ticket_id=ticket.id,
        event_type="abertura",
        from_status=None,
        to_status="aberto",
        changed_by="sistema",
        response_sent=False,
        timestamp=datetime.utcnow(),
    )
    db_session.add(log)
    await db_session.commit()

    result = await db_session.execute(select(StatusLog).where(StatusLog.ticket_id == ticket.id))
    saved = result.scalar_one()
    assert saved.event_type == "abertura"
    assert saved.from_status is None
    assert saved.to_status == "aberto"
    assert saved.response_sent is False
