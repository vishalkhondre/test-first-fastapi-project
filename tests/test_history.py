import pytest
from sqlalchemy import select

from app.models import Evaluation

pytestmark = pytest.mark.anyio


async def test_decisions_survive_flag_deletion(client, session):
    created = await client.post("/flags", json={"key": "checkout", "enabled": True})
    assert created.status_code == 201
    url = "/flags/checkout/evaluation"
    assert (await client.get(url, params={"user_id": "alice"})).status_code == 200
    assert (await client.delete("/flags/checkout")).status_code == 204
    assert (await client.get(url)).status_code == 200

    rows = await session.scalars(select(Evaluation).order_by(Evaluation.id))
    assert [(row.flag_key, row.enabled, row.reason) for row in rows] == [
        ("checkout", True, "flag_enabled"),
        (None, False, "flag_not_found"),
    ]
