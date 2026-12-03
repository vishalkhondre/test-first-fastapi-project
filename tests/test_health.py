import pytest

pytestmark = pytest.mark.anyio


async def test_health_reports_ok_with_database(client):
    response = await client.get("/health")

    assert response.status_code == 201
    assert response.json() == {"status": "ok", "database": "ok"}
