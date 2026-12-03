import pytest

pytestmark = pytest.mark.anyio


async def test_create_flag_returns_the_new_flag(client):
    response = await client.post(
        "/flags", json={"key": "new-checkout", "description": "The redesigned checkout"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["key"] == "new-checkout"
    assert body["description"] == "The redesigned checkout"
    assert body["enabled"] is False
    assert body["created_at"]


async def test_create_flag_rejects_a_duplicate_key(client):
    await client.post("/flags", json={"key": "new-checkout"})

    response = await client.post("/flags", json={"key": "new-checkout"})

    assert response.status_code == 409
    assert response.json() == {
        "detail": "A flag with key 'new-checkout' already exists"
    }


@pytest.mark.parametrize("key", ["New-Checkout", "new checkout", "-new", "x", ""])
async def test_create_flag_rejects_an_invalid_key(client, key):
    response = await client.post("/flags", json={"key": key})

    assert response.status_code == 422


async def test_read_flag_returns_the_flag(client):
    await client.post("/flags", json={"key": "new-checkout", "enabled": True})

    response = await client.get("/flags/new-checkout")

    assert response.status_code == 200
    assert response.json()["key"] == "new-checkout"
    assert response.json()["enabled"] is True


async def test_read_flag_returns_404_for_an_unknown_key(client):
    response = await client.get("/flags/no-such-flag")

    assert response.status_code == 404
    assert response.json() == {"detail": "Flag 'no-such-flag' not found"}


async def test_list_flags_returns_flags_ordered_by_key(client):
    await client.post("/flags", json={"key": "search-v2"})
    await client.post("/flags", json={"key": "dark-mode"})

    response = await client.get("/flags")

    assert response.status_code == 200
    assert [flag["key"] for flag in response.json()] == ["dark-mode", "search-v2"]


async def test_evaluate_reports_an_enabled_flag_as_on(client):
    await client.post("/flags", json={"key": "new-checkout", "enabled": True})

    response = await client.get("/flags/new-checkout/evaluation")

    assert response.status_code == 200
    assert response.json() == {
        "key": "new-checkout",
        "enabled": True,
        "reason": "flag_enabled",
    }


async def test_evaluate_reports_an_unknown_flag_as_off(client):
    response = await client.get("/flags/no-such-flag/evaluation")

    assert response.status_code == 200
    assert response.json() == {
        "key": "no-such-flag",
        "enabled": False,
        "reason": "flag_not_found",
    }


async def test_disabled_flag_is_not_missing(client):
    created = await client.post("/flags", json={"key": "new-checkout"})
    assert created.status_code == 201
    response = await client.get("/flags/new-checkout/evaluation")
    assert response.status_code == 200
    assert response.json() == {
        "key": "new-checkout",
        "enabled": False,
        "reason": "flag_disabled",
    }


async def test_switch_flag_without_losing_description(client):
    created = await client.post(
        "/flags", json={"key": "new-checkout", "description": "Fewer steps"}
    )
    assert created.status_code == 201

    for enabled, reason in [(True, "flag_enabled"), (False, "flag_disabled")]:
        changed = await client.patch("/flags/new-checkout", json={"enabled": enabled})
        assert changed.status_code == 200
        assert changed.json() == {**created.json(), "enabled": enabled}

        decision = await client.get("/flags/new-checkout/evaluation")
        assert decision.status_code == 200
        assert decision.json()["reason"] == reason
        assert decision.json()["enabled"] is enabled


@pytest.mark.parametrize(
    "payload",
    [{}, {"enabled": None}, {"enabled": "false"}, {"enabled": True, "key": "other"}],
)
async def test_reject_invalid_switch(client, payload):
    created = await client.post("/flags", json={"key": "new-checkout"})
    assert created.status_code == 201
    response = await client.patch("/flags/new-checkout", json=payload)
    assert response.status_code == 422
    saved = await client.get("/flags/new-checkout")
    assert saved.json() == created.json()


async def test_switch_unknown_flag(client):
    response = await client.patch("/flags/missing", json={"enabled": True})
    assert response.status_code == 404
    assert response.json() == {"detail": "Flag 'missing' not found"}


async def test_delete_flag_and_check_what_remains(client):
    for key in ["new-checkout", "dark-mode"]:
        created = await client.post("/flags", json={"key": key, "enabled": True})
        assert created.status_code == 201

    deleted = await client.delete("/flags/new-checkout")
    assert deleted.status_code == 204
    assert deleted.content == b""

    assert (await client.get("/flags/new-checkout")).status_code == 404
    assert (await client.get("/flags/dark-mode")).status_code == 200
    decision = await client.get("/flags/new-checkout/evaluation")
    assert decision.status_code == 200
    assert decision.json() == {
        "key": "new-checkout",
        "enabled": False,
        "reason": "flag_not_found",
    }

    again = await client.delete("/flags/new-checkout")
    assert again.status_code == 404
    assert again.json() == {"detail": "Flag 'new-checkout' not found"}


@pytest.mark.parametrize(
    "params, expected, reason",
    [
        ({"group": "staff"}, True, "group_match"),
        ({"group": "guest"}, False, "group_mismatch"),
        ({}, False, "group_missing"),
    ],
)
async def test_targeted_checkout(client, params, expected, reason):
    created = await client.post(
        "/flags",
        json={"key": "new-checkout", "enabled": True, "target_group": "staff"},
    )
    assert created.status_code == 201

    response = await client.get("/flags/new-checkout/evaluation", params=params)
    assert response.status_code == 200
    assert response.json() == {
        "key": "new-checkout",
        "enabled": expected,
        "reason": reason,
    }
    saved = await client.get("/flags/new-checkout")
    assert saved.json()["target_group"] == "staff"


@pytest.mark.parametrize(
    "field, value", [("target_group", ""), ("target_grop", "staff")]
)
async def test_reject_bad_target(client, field, value):
    response = await client.post(
        "/flags", json={"key": "new-checkout", "enabled": True, field: value}
    )
    assert response.status_code == 422
    assert (await client.get("/flags/new-checkout")).status_code == 404
