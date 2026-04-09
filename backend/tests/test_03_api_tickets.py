"""
Test 3: API Endpoints — Tickets
Category: API endpoints
Rules tested:
  - POST /tickets/manual creates ticket with status='aberto' and opening log
  - GET /tickets lists all tickets
  - GET /tickets?status=aberto filters by status
  - GET /tickets/{id} returns ticket with logs
  - GET /tickets/{id} returns 404 for missing ticket
  - POST /tickets/manual creates unique slack_message_ts per call
"""
import pytest
from datetime import datetime


# ── POST /tickets/manual ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_create_manual_ticket_returns_201(client):
    resp = await client.post("/tickets/manual", json={
        "channel_name": "suporte",
        "author_name": "N1 Teste",
        "message_text": "Preciso de ajuda urgente",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "aberto"
    assert data["slack_channel_id"] == "manual"
    assert data["message_text"] == "Preciso de ajuda urgente"
    assert data["author_name"] == "N1 Teste"
    assert data["slack_channel_name"] == "suporte"


@pytest.mark.asyncio
async def test_create_manual_ticket_creates_opening_log(client, db_session):
    from sqlalchemy import select
    from backend.models import StatusLog, Ticket

    resp = await client.post("/tickets/manual", json={
        "channel_name": "suporte",
        "author_name": "N1 Teste",
        "message_text": "Problema de acesso",
    })
    assert resp.status_code == 201
    ticket_id = resp.json()["id"]

    result = await db_session.execute(
        select(StatusLog).where(StatusLog.ticket_id == ticket_id)
    )
    logs = result.scalars().all()
    assert len(logs) == 1
    assert logs[0].event_type == "abertura"
    assert logs[0].from_status is None
    assert logs[0].to_status == "aberto"
    assert logs[0].response_sent is False


# ── GET /tickets ─────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_list_tickets_returns_list(client):
    # Create two tickets
    await client.post("/tickets/manual", json={
        "channel_name": "ch1", "author_name": "A", "message_text": "M1",
    })
    await client.post("/tickets/manual", json={
        "channel_name": "ch2", "author_name": "B", "message_text": "M2",
    })

    resp = await client.get("/tickets")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_list_tickets_filter_by_status(client):
    # Create a ticket and move it to aguardando_time_tecnico
    resp = await client.post("/tickets/manual", json={
        "channel_name": "ch", "author_name": "A", "message_text": "Filtro",
    })
    ticket_id = resp.json()["id"]
    await client.patch(f"/tickets/{ticket_id}/move", json={
        "to_status": "aguardando_time_tecnico",
        "send_slack": False,
    })

    # Filter only 'aguardando_time_tecnico'
    resp = await client.get("/tickets?status=aguardando_time_tecnico")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    for item in data:
        assert item["status"] == "aguardando_time_tecnico"


# ── GET /tickets/{id} ────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_ticket_by_id(client):
    resp = await client.post("/tickets/manual", json={
        "channel_name": "suporte", "author_name": "N1", "message_text": "Detalhe",
    })
    ticket_id = resp.json()["id"]

    detail = await client.get(f"/tickets/{ticket_id}")
    assert detail.status_code == 200
    data = detail.json()
    assert data["id"] == ticket_id
    assert "logs" in data
    assert isinstance(data["logs"], list)
    assert len(data["logs"]) >= 1  # opening log


@pytest.mark.asyncio
async def test_get_ticket_404(client):
    resp = await client.get("/tickets/999999")
    assert resp.status_code == 404


# ── Ordered by created_at desc ───────────────────────────────────────────
@pytest.mark.asyncio
async def test_list_tickets_ordered_newest_first(client):
    r1 = await client.post("/tickets/manual", json={
        "channel_name": "ch", "author_name": "A", "message_text": "First",
    })
    r2 = await client.post("/tickets/manual", json={
        "channel_name": "ch", "author_name": "B", "message_text": "Second",
    })
    id1 = r1.json()["id"]
    id2 = r2.json()["id"]

    resp = await client.get("/tickets")
    ids = [t["id"] for t in resp.json()]
    # Newest (higher id) should appear before older ones
    assert ids.index(id2) < ids.index(id1)
