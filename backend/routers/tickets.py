import os
import uuid
import urllib.parse
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.models import Ticket, StatusLog, Column, Setting, TERMINAL_STATUSES, TERMINAL_REACTIONS
from backend.schemas import (
    TicketOut, TicketDetail, MoveRequest, CreateTicketRequest, ThreadMessageOut,
    QuickMoveRequest, ConfirmMoveRequest, StarRequest, PositionItem, SendSlackRequest,
)
from backend.services import slack_client as sc

router = APIRouter(prefix="/tickets", tags=["tickets"])

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
_REAL_UPLOADS = os.path.realpath(UPLOADS_DIR)
os.makedirs(UPLOADS_DIR, exist_ok=True)


async def _get_token(session: AsyncSession) -> str | None:
    result = await session.execute(select(Setting).where(Setting.key == "slack_token"))
    s = result.scalar_one_or_none()
    return s.value if s else None


async def _get_column(session: AsyncSession, key: str) -> Column | None:
    result = await session.execute(select(Column).where(Column.key == key))
    return result.scalar_one_or_none()


async def _apply_column_reactions(session: AsyncSession, token: str, ticket: Ticket, from_key: str, to_key: str) -> list[str]:
    errors: list[str] = []
    old_col = await _get_column(session, from_key)
    new_col = await _get_column(session, to_key)

    if old_col and old_col.slack_reaction_leave and ticket.slack_channel_id != "manual":
        try:
            await sc.remove_reaction(token, ticket.slack_channel_id, ticket.slack_message_ts, old_col.slack_reaction_leave)
        except Exception as e:
            errors.append("Falha ao remover reação de saída: " + str(e))

    if new_col and new_col.slack_reaction_enter and ticket.slack_channel_id != "manual":
        try:
            await sc.add_reaction(token, ticket.slack_channel_id, ticket.slack_message_ts, new_col.slack_reaction_enter)
        except Exception as e:
            errors.append("Falha ao adicionar reação de entrada: " + str(e))

    return errors


def _opening_log(ticket_id: int, to_status: str, changed_by: str) -> StatusLog:
    return StatusLog(
        ticket_id=ticket_id,
        event_type="abertura",
        from_status=None,
        to_status=to_status,
        changed_by=changed_by,
        response_sent=False,
        timestamp=datetime.now(timezone.utc),
    )


# ── List / Get ─────────────────────────────────────────────────────────────

@router.get("", response_model=list[TicketOut])
async def list_tickets(status: str | None = None, db: AsyncSession = Depends(get_db)):
    query = select(Ticket).order_by(Ticket.created_at.desc())
    if status:
        query = query.where(Ticket.status == status)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{ticket_id}", response_model=TicketDetail)
async def get_ticket(ticket_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Ticket).options(selectinload(Ticket.logs)).where(Ticket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")
    if ticket.has_new_activity:
        ticket.has_new_activity = False
        await db.commit()
        await db.refresh(ticket)
    return ticket


@router.get("/{ticket_id}/thread", response_model=list[ThreadMessageOut])
async def get_thread(ticket_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")
    if ticket.slack_channel_id == "manual":
        return []
    token = await _get_token(db)
    if not token:
        return []
    try:
        messages = await sc.fetch_thread_replies(token, ticket.slack_channel_id, ticket.slack_thread_ts)
    except Exception as e:
        raise HTTPException(status_code=502, detail="Erro ao buscar thread: " + str(e))

    seen_users: dict[str, dict] = {}
    result_messages: list[dict] = []
    for msg in messages:
        user_id = msg.get("user", "")
        if user_id:
            if user_id not in seen_users:
                seen_users[user_id] = await sc.get_user_info(token, user_id)
            user_info = seen_users[user_id]
        else:
            user_info = {"name": "Bot/Sistema", "avatar": ""}
        files = []
        for f in msg.get("files", []):
            url_private = f.get("url_private", "")
            proxy_url = "/slack/files/proxy?url=" + urllib.parse.quote(url_private, safe="") if url_private else ""
            files.append({
                "id": f.get("id", ""),
                "name": f.get("name", ""),
                "mimetype": f.get("mimetype", "application/octet-stream"),
                "size": f.get("size", 0),
                "proxy_url": proxy_url,
            })
        result_messages.append({
            "ts": msg["ts"],
            "author_name": user_info["name"],
            "author_avatar": user_info["avatar"],
            "text": msg.get("text", ""),
            "is_root": msg["ts"] == ticket.slack_thread_ts,
            "files": files,
        })
    return result_messages


# ── Create ─────────────────────────────────────────────────────────────────

@router.post("/manual", status_code=201, response_model=TicketOut)
async def create_manual_ticket(body: CreateTicketRequest, db: AsyncSession = Depends(get_db)):
    ts = "manual-" + uuid.uuid4().hex
    # position = number of tickets already in "aberto"
    count_res = await db.execute(select(Ticket).where(Ticket.status == "aberto"))
    col_position = len(count_res.scalars().all())
    ticket = Ticket(
        slack_channel_id="manual",
        slack_channel_name=body.channel_name or "manual",
        slack_message_ts=ts,
        slack_thread_ts=ts,
        author_name=body.author_name or "Usuário Teste",
        author_avatar="",
        message_text=body.message_text,
        channel_permalink="",
        status="aberto",
        column_position=col_position,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(ticket)
    await db.flush()
    db.add(_opening_log(ticket.id, "aberto", "usuario"))
    await db.commit()
    await db.refresh(ticket)
    return ticket


# ── Star ───────────────────────────────────────────────────────────────────

@router.patch("/{ticket_id}/star")
async def toggle_star(ticket_id: int, body: StarRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")
    ticket.is_starred = body.is_starred
    await db.commit()
    return {"ok": True}


# ── Batch position update ──────────────────────────────────────────────────

@router.patch("/batch-position")
async def batch_position(items: list[PositionItem], db: AsyncSession = Depends(get_db)):
    ids = [item.id for item in items]
    result = await db.execute(select(Ticket).where(Ticket.id.in_(ids)))
    tickets = {t.id: t for t in result.scalars().all()}
    for item in items:
        if item.id in tickets:
            tickets[item.id].column_position = item.column_position
    await db.commit()
    return {"ok": True}


# ── Quick move (no log) ────────────────────────────────────────────────────

@router.patch("/{ticket_id}/quick-move")
async def quick_move(ticket_id: int, body: QuickMoveRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")

    from_key = ticket.status
    ticket.status = body.to_status
    ticket.column_position = body.column_position
    ticket.updated_at = datetime.now(timezone.utc)

    errors: list[str] = []
    if from_key != body.to_status:
        token = await _get_token(db)
        if token:
            errors = await _apply_column_reactions(db, token, ticket, from_key, body.to_status)

    await db.commit()
    result_data: dict = {"ok": True}
    if errors:
        result_data["warnings"] = errors
    return result_data


# ── Confirm move (write log after 1 min) ───────────────────────────────────

@router.post("/{ticket_id}/confirm-move")
async def confirm_move(ticket_id: int, body: ConfirmMoveRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")

    try:
        moved_at = datetime.fromisoformat(body.moved_at.replace("Z", "+00:00"))
    except ValueError:
        moved_at = datetime.now(timezone.utc)

    log = StatusLog(
        ticket_id=ticket.id,
        event_type="movimentacao",
        from_status=body.from_status,
        to_status=body.to_status,
        changed_by="usuario",
        response_sent=False,
        timestamp=moved_at,
    )
    db.add(log)
    await db.commit()
    return {"ok": True}


# ── Send Slack message from card detail ────────────────────────────────────

@router.post("/{ticket_id}/send-slack")
async def send_slack(ticket_id: int, body: SendSlackRequest, db: AsyncSession = Depends(get_db)):
    if not body.text.strip():
        raise HTTPException(status_code=422, detail="Texto da mensagem é obrigatório")
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")
    if ticket.slack_channel_id == "manual":
        raise HTTPException(status_code=400, detail="Tickets manuais não têm thread no Slack")
    token = await _get_token(db)
    if not token:
        raise HTTPException(status_code=400, detail="Slack token não configurado")

    errors: list[str] = []
    try:
        await sc.post_message(token, ticket.slack_channel_id, ticket.slack_thread_ts, body.text)
    except Exception as e:
        raise HTTPException(status_code=502, detail="Falha ao postar mensagem: " + str(e))

    for filename in body.media_filenames:
        bare_name = os.path.basename(filename)
        filepath = os.path.join(UPLOADS_DIR, bare_name)
        real_fp = os.path.realpath(filepath)
        if not real_fp.startswith(_REAL_UPLOADS + os.sep):
            continue
        if os.path.exists(filepath):
            try:
                await sc.upload_file(token, ticket.slack_channel_id, ticket.slack_thread_ts, filepath, bare_name)
                os.remove(filepath)
            except Exception as e:
                errors.append("Falha no upload " + bare_name + ": " + str(e))

    log = StatusLog(
        ticket_id=ticket.id,
        event_type="mensagem",
        from_status=ticket.status,
        to_status=ticket.status,
        changed_by="usuario",
        response_sent=True,
        response_text=body.text,
        media_filename=", ".join(body.media_filenames) if body.media_filenames else None,
        timestamp=datetime.now(timezone.utc),
    )
    db.add(log)
    await db.commit()

    if errors:
        return {"ok": True, "warnings": errors}
    return {"ok": True}


# ── Full move (from card detail — enforces Slack for terminal) ─────────────

@router.patch("/{ticket_id}/move")
async def move_ticket(ticket_id: int, body: MoveRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")

    is_terminal = body.to_status in TERMINAL_STATUSES
    if is_terminal and (not body.response_text or not body.response_text.strip()):
        raise HTTPException(status_code=422, detail="Mover para " + body.to_status + " exige resposta obrigatória")

    if is_terminal:
        body = MoveRequest(
            to_status=body.to_status,
            send_slack=True,
            response_text=body.response_text,
            media_filenames=body.media_filenames,
        )

    errors: list[str] = []
    from_key = ticket.status

    if body.send_slack:
        if not body.response_text or not body.response_text.strip():
            raise HTTPException(status_code=422, detail="Texto de resposta obrigatório")
        token = await _get_token(db)
        if not token:
            raise HTTPException(status_code=400, detail="Slack token não configurado")
        try:
            await sc.post_message(token, ticket.slack_channel_id, ticket.slack_thread_ts, body.response_text)
        except Exception as e:
            raise HTTPException(status_code=502, detail="Falha ao postar: " + str(e))

        for filename in body.media_filenames:
            bare_name = os.path.basename(filename)
            filepath = os.path.join(UPLOADS_DIR, bare_name)
            real_fp = os.path.realpath(filepath)
            if not real_fp.startswith(_REAL_UPLOADS + os.sep):
                continue
            if os.path.exists(filepath):
                try:
                    await sc.upload_file(token, ticket.slack_channel_id, ticket.slack_thread_ts, filepath, bare_name)
                    os.remove(filepath)
                except Exception as e:
                    errors.append("Falha upload " + bare_name + ": " + str(e))

        if body.to_status in TERMINAL_REACTIONS:
            try:
                await sc.add_reaction(token, ticket.slack_channel_id, ticket.slack_message_ts, TERMINAL_REACTIONS[body.to_status])
            except Exception as e:
                errors.append("Falha reação: " + str(e))

    # Apply column reactions
    token2 = await _get_token(db)
    if token2:
        r_errs = await _apply_column_reactions(db, token2, ticket, from_key, body.to_status)
        errors.extend(r_errs)

    log = StatusLog(
        ticket_id=ticket.id,
        event_type="movimentacao",
        from_status=from_key,
        to_status=body.to_status,
        changed_by="usuario",
        response_sent=body.send_slack,
        response_text=body.response_text,
        media_filename=", ".join(body.media_filenames) if body.media_filenames else None,
        timestamp=datetime.now(timezone.utc),
    )
    db.add(log)
    ticket.status = body.to_status
    ticket.updated_at = datetime.now(timezone.utc)
    await db.commit()

    if errors:
        return {"ok": True, "warnings": errors}
    return {"ok": True}


# ── Delete ─────────────────────────────────────────────────────────────────

@router.delete("/{ticket_id}")
async def delete_ticket(ticket_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket não encontrado")
    await db.execute(delete(StatusLog).where(StatusLog.ticket_id == ticket_id))
    await db.execute(delete(Ticket).where(Ticket.id == ticket_id))
    await db.commit()
    return {"ok": True}


@router.post("/{ticket_id}/retry-slack")
async def retry_slack(ticket_id: int, body: MoveRequest, db: AsyncSession = Depends(get_db)):
    return await move_ticket(ticket_id, body, db)
