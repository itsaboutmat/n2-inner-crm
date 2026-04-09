from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from backend.database import get_db
from backend.models import Setting, SyncCursor
from backend.schemas import SettingIn, ChannelIn, ChannelOut

router = APIRouter(prefix="/settings", tags=["settings"])

MASKED = "***"
SENSITIVE_KEYS = {"slack_token"}

# Allowlist of keys that the UI is permitted to write.
# Prevents clients from injecting arbitrary keys into the settings table.
WRITABLE_KEYS = {
    "slack_token",
    "polling_interval",
    "aging_threshold_warning",
    "aging_threshold_critical",
}


@router.get("")
async def get_settings(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Setting))
    settings = result.scalars().all()
    return {
        s.key: MASKED if s.key in SENSITIVE_KEYS else s.value
        for s in settings
    }


@router.put("")
async def upsert_setting(body: SettingIn, db: AsyncSession = Depends(get_db)):
    # Security: only allow known, expected keys to be written.
    if body.key not in WRITABLE_KEYS:
        raise HTTPException(status_code=400, detail=f"Chave não permitida: '{body.key}'")

    stmt = sqlite_insert(Setting).values(key=body.key, value=body.value)
    stmt = stmt.on_conflict_do_update(index_elements=["key"], set_={"value": body.value})
    await db.execute(stmt)
    await db.commit()
    return {"ok": True}


@router.get("/channels", response_model=list[ChannelOut])
async def list_channels(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SyncCursor))
    cursors = result.scalars().all()
    return [
        ChannelOut(
            channel_id=c.channel_id,
            channel_name=c.channel_name,
            last_synced_ts=c.last_synced_ts,
            last_synced_at=c.last_synced_at,
        )
        for c in cursors
    ]


@router.post("/channels", status_code=201)
async def add_channel(body: ChannelIn, db: AsyncSession = Depends(get_db)):
    stmt = sqlite_insert(SyncCursor).values(
        channel_id=body.channel_id,
        channel_name=body.channel_name,
        last_synced_ts=None,
        last_synced_at=None,
    ).on_conflict_do_nothing(index_elements=["channel_id"])
    await db.execute(stmt)
    await db.commit()
    return {"ok": True}


@router.delete("/channels/{channel_id}")
async def remove_channel(channel_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SyncCursor).where(SyncCursor.channel_id == channel_id))
    cursor = result.scalar_one_or_none()
    if not cursor:
        raise HTTPException(status_code=404, detail="Canal não encontrado")
    await db.execute(delete(SyncCursor).where(SyncCursor.channel_id == channel_id))
    await db.commit()
    return {"ok": True}
