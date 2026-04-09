from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import select

DATABASE_URL = "sqlite+aiosqlite:///./crm.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    import backend.models  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _seed_columns()


async def _seed_columns() -> None:
    from backend.models import Column, DEFAULT_COLUMNS
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Column))
        if result.scalars().first() is not None:
            return  # already seeded
        for data in DEFAULT_COLUMNS:
            session.add(Column(**data))
        await session.commit()
