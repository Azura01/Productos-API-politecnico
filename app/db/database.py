"""
Async SQLAlchemy engine, session factory, and base declarative class.

Key design decisions:
  • asyncpg driver → non-blocking I/O; the event-loop is never stalled by DB calls.
  • Connection pooling → QueuePool with sensible defaults; tunable via settings.
  • get_db dependency → yields a session per request, commits on success,
    rolls back on any exception (guarantees ACID atomicity at the HTTP layer).
  • Base.metadata is imported by alembic env.py for auto-generated migrations.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


# ── Engine ────────────────────────────────────────────────────────────────────

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_pre_ping=True,          # validates connections before checkout
    echo=settings.DEBUG,         # log SQL only in debug mode
    future=True,
    connect_args={
        "statement_cache_size": 0,
    },
)


# ── Session Factory ───────────────────────────────────────────────────────────

AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,      # keeps attrs accessible after commit
    autocommit=False,
    autoflush=False,
)


# ── Declarative Base ──────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """All ORM models inherit from this class.

    SQLAlchemy reads the metadata from subclasses to create / migrate tables
    via Alembic. No __abstract__ = True needed — Base itself is not mapped.
    """
    pass


# ── FastAPI Dependency ────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a transactional async session.

    Usage in routers:
        async def my_endpoint(db: AsyncSession = Depends(get_db)) -> ...:
            ...

    The session is committed if the handler returns without raising, and
    rolled back otherwise, satisfying the ACID isolation requirement.
    """
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Lifespan helpers (used by app factory) ────────────────────────────────────

async def create_tables() -> None:
    """Create all tables defined in the metadata (dev / test convenience).

    In production you should use Alembic migrations instead.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database.tables_created")


async def dispose_engine() -> None:
    """Gracefully close all pooled connections on application shutdown."""
    await engine.dispose()
    logger.info("database.engine_disposed")
