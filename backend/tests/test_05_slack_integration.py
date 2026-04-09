"""
Test 5: Slack Integration — mocked external services
Category: External integrations
Rules tested:
  - move_ticket with send_slack=True calls post_message (rule 6.2)
  - move to finalizado calls post_message AND add_reaction white_check_mark (rule 6.3)
  - move to descartado calls post_message AND add_reaction x (rule 6.4)
  - send_slack=True without response_text returns 422 (rule 6.2)
  - Upload file endpoint accepts jpg/png/pdf and rejects other types (rule 8)
"""
import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime
from backend.models import Ticket, Setting


async def _setup_token(db_session):
    db_session.add(Setting(key="slack_token", value="xoxp-fake-token"))
    await db_session.commit()


async def _create_ticket(db_session, ts_suffix="111100") -> Ticket:
    ticket = Ticket(
        slack_channel_id="C_SLACK",
        slack_channel_name="suporte",
        slack_message_ts=f"1111111111.{ts_suffix}",
        slack_thread_ts=f"1111111111.{ts_suffix}",
        author_name="N1 User",
        author_avatar="",
        message_text="Slack ticket",
        channel_permalink="",
        status="aberto",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db_session.add(ticket)
    await db_session.commit()
    await db_session.refresh(ticket)
    return ticket


# ── Rule 6.2: send_slack=True calls post_message ──────────────────────────
@pytest.mark.asyncio
async def test_send_slack_calls_post_message(client, db_session):
    await _setup_token(db_session)
    ticket = await _create_ticket(db_session, "111200")

    with patch("backend.routers.tickets.sc.post_message", new_callable=AsyncMock) as mock_post, \
         patch("backend.routers.tickets.sc.add_reaction", new_callable=AsyncMock):
        resp = await client.patch(
            f"/tickets/{ticket.id}/move",
            json={
                "to_status": "aguardando_time_tecnico",
                "send_slack": True,
                "response_text": "Encaminhado para o time técnico.",
            },
        )
        assert resp.status_code == 200
        mock_post.assert_called_once_with(
            "xoxp-fake-token",
            "C_SLACK",
            f"1111111111.111200",
            "Encaminhado para o time técnico.",
        )


# ── Rule 6.3: finalizado calls post_message + add_reaction white_check_mark
@pytest.mark.asyncio
async def test_finalizado_calls_post_and_reaction(client, db_session):
    await _setup_token(db_session)
    ticket = await _create_ticket(db_session, "111300")

    with patch("backend.routers.tickets.sc.post_message", new_callable=AsyncMock) as mock_post, \
         patch("backend.routers.tickets.sc.add_reaction", new_callable=AsyncMock) as mock_react:
        resp = await client.patch(
            f"/tickets/{ticket.id}/move",
            json={
                "to_status": "finalizado",
                "response_text": "Problema resolvido!",
            },
        )
        assert resp.status_code == 200
        mock_post.assert_called_once()
        mock_react.assert_called_once_with(
            "xoxp-fake-token",
            "C_SLACK",
            f"1111111111.111300",
            "white_check_mark",
        )


# ── Rule 6.4: descartado calls post_message + add_reaction x ─────────────
@pytest.mark.asyncio
async def test_descartado_calls_post_and_reaction_x(client, db_session):
    await _setup_token(db_session)
    ticket = await _create_ticket(db_session, "111400")

    with patch("backend.routers.tickets.sc.post_message", new_callable=AsyncMock) as mock_post, \
         patch("backend.routers.tickets.sc.add_reaction", new_callable=AsyncMock) as mock_react:
        resp = await client.patch(
            f"/tickets/{ticket.id}/move",
            json={
                "to_status": "descartado",
                "response_text": "Ticket duplicado.",
            },
        )
        assert resp.status_code == 200
        mock_post.assert_called_once()
        mock_react.assert_called_once_with(
            "xoxp-fake-token",
            "C_SLACK",
            f"1111111111.111400",
            "x",
        )


# ── Rule 6.2: send_slack=True without text -> 422 ────────────────────────
@pytest.mark.asyncio
async def test_send_slack_without_text_returns_422(client, db_session):
    await _setup_token(db_session)
    ticket = await _create_ticket(db_session, "111500")

    resp = await client.patch(
        f"/tickets/{ticket.id}/move",
        json={"to_status": "aguardando_retorno_parceiro_terceiro", "send_slack": True},
    )
    assert resp.status_code == 422


# ── Rule 6.3: Slack error on finalizado does not silently succeed ─────────
@pytest.mark.asyncio
async def test_slack_post_failure_returns_502(client, db_session):
    await _setup_token(db_session)
    ticket = await _create_ticket(db_session, "111600")

    with patch("backend.routers.tickets.sc.post_message", side_effect=Exception("Network error")):
        resp = await client.patch(
            f"/tickets/{ticket.id}/move",
            json={"to_status": "finalizado", "response_text": "Done"},
        )
        assert resp.status_code == 502
        assert "Falha" in resp.json()["detail"]


# ── Rule 8: upload endpoint accepts jpg/png/pdf ───────────────────────────
@pytest.mark.asyncio
async def test_upload_accepts_jpg(client):
    files = {"file": ("test.jpg", b"fake-jpeg-bytes", "image/jpeg")}
    resp = await client.post("/slack/upload", files=files)
    assert resp.status_code == 200
    assert resp.json()["filename"].endswith(".jpg")


@pytest.mark.asyncio
async def test_upload_accepts_pdf(client):
    files = {"file": ("report.pdf", b"%PDF-fake", "application/pdf")}
    resp = await client.post("/slack/upload", files=files)
    assert resp.status_code == 200
    assert resp.json()["filename"].endswith(".pdf")


@pytest.mark.asyncio
async def test_upload_accepts_mp4(client):
    """MP4 is now an allowed extension for video support."""
    files = {"file": ("video.mp4", b"fake-video", "video/mp4")}
    resp = await client.post("/slack/upload", files=files)
    assert resp.status_code == 200
    assert resp.json()["filename"].endswith(".mp4")
    assert resp.json()["original_name"] == "video.mp4"


@pytest.mark.asyncio
async def test_upload_rejects_exe(client):
    files = {"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")}
    resp = await client.post("/slack/upload", files=files)
    assert resp.status_code == 400
