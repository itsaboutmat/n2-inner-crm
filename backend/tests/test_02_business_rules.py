"""
Test 2: Business Rules — ticket move validation
Category: Business rules
Rules tested:
  - Rule 6.2: move to invalid status -> 400
  - Rule 6.3: move to 'finalizado' requires response_text (422 if missing)
  - Rule 6.4: move to 'descartado' requires response_text (422 if missing)
  - Rule 6.2: move between columns 1-4 without Slack is allowed (silent move)
  - Rule 6.4: 'descartado' is reversible (can move back)
  - Rule 5.2: every move creates a StatusLog entry
  - Rule 11: Slack token is not exposed via GET /settings
"""
import pytest
from datetime import datetime
from sqlalchemy import select

from backend.models import Ticket, StatusLog, Setting


# ── Helper to create a ticket in the DB ──────────────────────────────────
async def _create_ticket(db_session, ts_suffix="000100") -> Ticket:
    ticket = Ticket(
        slack_channel_id="C001",
        slack_channel_name="geral",
        slack_message_ts=f"1234567890.{ts_suffix}",
        slack_thread_ts=f"1234567890.{ts_suffix}",
        author_name="Alice",
        author_avatar="",
        message_text="Preciso de ajuda",
        channel_permalink="",
        status="aberto",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db_session.add(ticket)
    await db_session.commit()
    await db_session.refresh(ticket)
    return ticket


# ── Rule 6.2: columns are dynamic, any status can be moved to ────────────────────────────────────
@pytest.mark.asyncio
async def test_move_to_any_status_accepted(client, db_session):
    """With dynamic columns, tickets can be moved to any status key (no validation required)."""
    ticket = await _create_ticket(db_session, "000200")
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "custom_status", "send_slack": False},
    )
    assert resp.status_code == 200
    assert resp.json()["ok"] is True

    # Verify status updated in DB
    await db_session.refresh(ticket)
    assert ticket.status == "custom_status"


# ── Rule 6.3: finalizado requires response_text ───────────────────────────
@pytest.mark.asyncio
async def test_move_to_finalizado_without_text_returns_422(client, db_session):
    ticket = await _create_ticket(db_session, "000300")
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "finalizado", "send_slack": False},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_move_to_finalizado_with_empty_text_returns_422(client, db_session):
    ticket = await _create_ticket(db_session, "000400")
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "finalizado", "response_text": "   "},
    )
    assert resp.status_code == 422


# ── Rule 6.4: descartado requires response_text ───────────────────────────
@pytest.mark.asyncio
async def test_move_to_descartado_without_text_returns_422(client, db_session):
    ticket = await _create_ticket(db_session, "000500")
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "descartado"},
    )
    assert resp.status_code == 422


# ── Rule 6.3: finalizado with text but no Slack token -> 400 (token missing)
@pytest.mark.asyncio
async def test_move_to_finalizado_with_text_no_token_returns_400(client, db_session):
    """
    Terminal statuses force send_slack=True internally.
    Without a Slack token configured, the endpoint must return 400.
    """
    ticket = await _create_ticket(db_session, "000600")
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "finalizado", "response_text": "Resolvido!"},
    )
    assert resp.status_code == 400
    assert "token" in resp.json()["detail"].lower()


# ── Rule 6.2: silent move between non-terminal statuses ──────────────────
@pytest.mark.asyncio
async def test_silent_move_between_open_statuses(client, db_session):
    ticket = await _create_ticket(db_session, "000700")
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "aguardando_time_tecnico", "send_slack": False},
    )
    assert resp.status_code == 200
    assert resp.json()["ok"] is True

    # Verify status updated in DB
    await db_session.refresh(ticket)
    assert ticket.status == "aguardando_time_tecnico"


# ── Rule 5.2: every move appends a StatusLog entry ───────────────────────
@pytest.mark.asyncio
async def test_move_creates_status_log(client, db_session):
    ticket = await _create_ticket(db_session, "000800")

    # Count logs before move
    before = await db_session.execute(
        select(StatusLog).where(StatusLog.ticket_id == ticket.id)
    )
    count_before = len(before.scalars().all())

    await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "aguardando_resposta_inter_departamento", "send_slack": False},
    )

    after = await db_session.execute(
        select(StatusLog).where(StatusLog.ticket_id == ticket.id)
    )
    logs = after.scalars().all()
    assert len(logs) == count_before + 1
    last_log = logs[-1]
    assert last_log.from_status == "aberto"
    assert last_log.to_status == "aguardando_resposta_inter_departamento"


# ── Rule 6.4: descartado is reversible ───────────────────────────────────
@pytest.mark.asyncio
async def test_descartado_is_reversible(client, db_session):
    """
    Once set to descartado (requires Slack token), we test the reversibility
    logic by directly updating the DB to 'descartado' then moving back.
    """
    ticket = await _create_ticket(db_session, "000900")

    # Manually set status to descartado (simulating a prior finalization)
    ticket.status = "descartado"
    await db_session.commit()

    # Move back to aberto (silent, no Slack required for non-terminal)
    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "aberto", "send_slack": False},
    )
    assert resp.status_code == 200
    await db_session.refresh(ticket)
    assert ticket.status == "aberto"


# ── Rule 11: Slack token masked in GET /settings ─────────────────────────
@pytest.mark.asyncio
async def test_slack_token_masked_in_settings(client, db_session):
    # Insert a fake token
    db_session.add(Setting(key="slack_token", value="xoxp-super-secret-token"))
    await db_session.commit()

    resp = await client.get("/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert "slack_token" in data
    assert data["slack_token"] == "***"
    assert "xoxp-super-secret-token" not in str(data)


# ── Rule: 404 for non-existent ticket ────────────────────────────────────
@pytest.mark.asyncio
async def test_move_nonexistent_ticket_returns_404(client):
    resp = await client.patch(
        "/tickets/99999/move",
        json={"to_status": "aguardando_time_tecnico"},
    )
    assert resp.status_code == 404
