import asyncio
import logging
from contextlib import asynccontextmanager
from sqlalchemy import select

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from backend.database import init_db, AsyncSessionLocal
from backend.models import Setting
from backend.routers import tickets, settings, slack, columns
from backend.services import sync_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def _get_polling_interval() -> int:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Setting).where(Setting.key == "polling_interval"))
        setting = result.scalar_one_or_none()
        try:
            return int(setting.value) if setting and setting.value else 5
        except ValueError:
            return 5


async def _schedule_polling():
    interval = await _get_polling_interval()
    scheduler.add_job(
        sync_service.sync_all_channels,
        "interval",
        minutes=interval,
        id="slack_sync",
        replace_existing=True,
    )
    logger.info("Polling configurado: a cada " + str(interval) + " minutos")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await _schedule_polling()
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="N2 Inner CRM", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tickets.router)
app.include_router(settings.router)
app.include_router(slack.router)
app.include_router(columns.router)


@app.get("/")
async def root():
    return {"status": "ok", "app": "N2 Inner CRM"}
