from unittest.mock import AsyncMock

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import flags
from app.db import get_session
from app.main import app
from app.models import Flag

pytestmark = pytest.mark.anyio
URL = "/flags/new-checkout/evaluation"


@pytest.fixture
def lookup_session(monkeypatch):
    monkeypatch.setattr(flags, "record_evaluation", AsyncMock())
    double = AsyncMock(spec=AsyncSession)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: double)
    return double


async def request_decision():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(URL)


async def test_missing_flag(lookup_session):
    lookup_session.scalar.return_value = None

    response = await request_decision()

    assert response.status_code == 200
    assert response.json() == {
        "key": "new-checkout",
        "enabled": False,
        "reason": "flag_not_found",
    }


async def test_enabled_flag(lookup_session):
    lookup_session.scalar.return_value = Flag(
        key="new-checkout", enabled=True, target_group=None, rollout=100
    )

    response = await request_decision()

    assert response.status_code == 200
    assert response.json()["reason"] == "flag_enabled"
    assert response.json()["enabled"] is True


async def test_lookup_timeout(lookup_session):
    lookup_session.scalar.side_effect = SQLAlchemyTimeoutError("pool busy")

    response = await request_decision()

    assert response.status_code == 503
    assert response.json() == {"detail": "Flag lookup timed out"}
    lookup_session.scalar.assert_awaited_once()
    flags.record_evaluation.assert_not_called()


async def test_unexpected_error_propagates(lookup_session):
    lookup_session.scalar.side_effect = RuntimeError("unexpected error")

    with pytest.raises(RuntimeError, match="unexpected error"):
        await request_decision()


async def test_write_follows_final_body(lookup_session):
    lookup_session.scalar.return_value = None
    events = []

    async def observe(scope, receive, send):
        async def forward(message):
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body"):
                events.append("body")

        await app(scope, receive, forward)

    async def write(*args):
        events.append("write")

    flags.record_evaluation.side_effect = write
    transport = ASGITransport(app=observe)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(URL)

    assert response.status_code == 200
    assert events == ["body", "write"]
    flags.record_evaluation.assert_awaited_once_with(None, False, "flag_not_found")
