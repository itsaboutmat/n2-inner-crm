import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import aiohttp

from backend.database import get_db
from backend.models import Setting
from backend.schemas import SyncStatus
from backend.services import sync_service

router = APIRouter(prefix="/slack", tags=["slack"])

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".mp4", ".mov", ".webm", ".gif", ".heic"}

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB


async def _get_token(db: AsyncSession) -> str | None:
    result = await db.execute(select(Setting).where(Setting.key == "slack_token"))
    setting = result.scalar_one_or_none()
    return setting.value if setting else None


@router.post("/sync")
async def manual_sync():
    await sync_service.sync_all_channels()
    return sync_service.get_sync_status()


@router.get("/sync/status", response_model=SyncStatus)
async def sync_status():
    return sync_service.get_sync_status()


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Formato não permitido: " + ext)

    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Arquivo muito grande. Limite: " + str(MAX_UPLOAD_BYTES // (1024 * 1024)) + " MB",
        )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    safe_name = timestamp + ext
    filepath = os.path.join(UPLOADS_DIR, safe_name)

    with open(filepath, "wb") as f:
        f.write(contents)

    return {"filename": safe_name, "original_name": file.filename}


@router.get("/files/proxy")
async def proxy_slack_file(url: str, db: AsyncSession = Depends(get_db)):
    token = await _get_token(db)
    if not token:
        raise HTTPException(status_code=400, detail="Slack token não configurado")

    async with aiohttp.ClientSession(headers={"Authorization": "Bearer " + token}) as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                raise HTTPException(status_code=resp.status, detail="Falha ao baixar arquivo do Slack")
            content = await resp.read()
            content_type = resp.headers.get("Content-Type", "application/octet-stream")

    return Response(content=content, media_type=content_type)
