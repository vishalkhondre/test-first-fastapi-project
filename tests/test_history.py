import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app import db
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


async def test_failed_write_keeps_decision(client, monkeypatch, caplog):
    def unavailable():
        raise SQLAlchemyError("cannot open log session")

    monkeypatch.setattr(db, "SessionFactory", unavailable)
    response = await client.get("/flags/unknown/evaluation")

    assert response.status_code == 200
    assert response.json()["reason"] == "flag_not_found"
    assert "Could not record evaluation" in caplog.messages
