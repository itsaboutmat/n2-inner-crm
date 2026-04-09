import re
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import Column, Ticket, Setting
from backend.schemas import ColumnOut, ColumnCreate, ColumnUpdate, PositionItem
from backend.services import slack_client as sc

router = APIRouter(prefix="/columns", tags=["columns"])


async def _get_token(db: AsyncSession) -> str | None:
    result = await db.execute(select(Setting).where(Setting.key == "slack_token"))
    s = result.scalar_one_or_none()
    return s.value if s else None


@router.patch("/batch-position")
async def batch_position(items: list[PositionItem], db: AsyncSession = Depends(get_db)):
    for item in items:
        result = await db.execute(select(Column).where(Column.id == item.id))
        col = result.scalar_one_or_none()
        if col:
            col.position = item.column_position
    await db.commit()
    return {"ok": True}


@router.get("", response_model=list[ColumnOut])
async def list_columns(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Column).order_by(Column.position))
    return result.scalars().all()


@router.post("", response_model=ColumnOut, status_code=201)
async def create_column(body: ColumnCreate, db: AsyncSession = Depends(get_db)):
    key = re.sub(r"[^a-z0-9]+", "_", body.name.lower().strip()).strip("_") or "coluna"
    suffix = 0
    base_key = key
    while True:
        candidate = key if suffix == 0 else base_key + "_" + str(suffix)
        exists = await db.execute(select(Column).where(Column.key == candidate))
        if not exists.scalar_one_or_none():
            key = candidate
            break
        suffix += 1

    max_pos = (await db.execute(select(func.max(Column.position)))).scalar() or 0
    col = Column(
        key=key,
        name=body.name,
        color=body.color,
        position=max_pos + 1,
        slack_reaction_enter=body.slack_reaction_enter,
        slack_reaction_leave=body.slack_reaction_leave,
    )
    db.add(col)
    await db.commit()
    await db.refresh(col)
    return col


@router.patch("/{column_id}", response_model=ColumnOut)
async def update_column(column_id: int, body: ColumnUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Column).where(Column.id == column_id))
    col = result.scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=404, detail="Coluna não encontrada")
    if body.name is not None:
        col.name = body.name
    if body.color is not None:
        col.color = body.color
    if body.position is not None:
        col.position = body.position
    if body.slack_reaction_enter is not None:
        col.slack_reaction_enter = body.slack_reaction_enter or None
    if body.slack_reaction_leave is not None:
        col.slack_reaction_leave = body.slack_reaction_leave or None
    await db.commit()
    await db.refresh(col)
    return col


@router.delete("/{column_id}")
async def delete_column(column_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Column).where(Column.id == column_id))
    col = result.scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=404, detail="Coluna não encontrada")

    # Move tickets in this column to the first other column
    first_other = await db.execute(
        select(Column).where(Column.id != column_id).order_by(Column.position)
    )
    first_col = first_other.scalars().first()
    fallback_key = first_col.key if first_col else "aberto"

    tickets_result = await db.execute(
        select(Ticket).where(Ticket.status == col.key)
    )
    for ticket in tickets_result.scalars().all():
        ticket.status = fallback_key

    await db.execute(delete(Column).where(Column.id == column_id))
    await db.commit()
    return {"ok": True, "moved_to": fallback_key}
