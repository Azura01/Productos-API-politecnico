"""
Pytest configuration — async-first test fixtures.

Uses an in-memory SQLite database for unit/integration tests so no
external services are needed in CI.  Redis tests use fakeredis.

Fixtures:
  engine      → creates all tables in SQLite (isolated per test session)
  db_session  → rolls back after each test (test isolation without re-creating tables)
  client      → async httpx TestClient wired to the FastAPI app
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.db.database import Base, get_db
from app.main import create_app

# SQLite async URL (no external DB required)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="session")
async def engine():
    _engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield _engine
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await _engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine):
    """Each test gets its own transaction, rolled back on teardown."""
    async_session = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with async_session() as session:
        async with session.begin():
            yield session
            await session.rollback()


@pytest_asyncio.fixture
async def client(db_session):
    """Async HTTPX client pointed at the test app with DB overridden."""
    app = create_app()

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
