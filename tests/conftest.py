import os
from collections.abc import AsyncIterator

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app import db
from app.db import get_session
from app.main import app
from app.models import Base

LOCAL_DB = "postgresql+asyncpg://postgres:postgres@db:5432/"


def checked_test_url() -> str:
    if (
        os.getenv("DATABASE_URL") != LOCAL_DB + "flagpost"
        or os.getenv("TEST_DATABASE_URL") != LOCAL_DB + "flagpost_test"
    ):
        raise RuntimeError("Use the course Compose databases for API tests")
    return LOCAL_DB + "flagpost_test"


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only."""
    return "asyncio"


@pytest.fixture
async def session(monkeypatch) -> AsyncIterator[AsyncSession]:
    """A session on the test database, with empty tables for every test."""
    engine = create_async_engine(checked_test_url(), poolclass=NullPool)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(db, "SessionFactory", factory)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """An HTTP client that calls the app in-process, using the test session."""

    async def use_test_session() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[get_session] = use_test_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
