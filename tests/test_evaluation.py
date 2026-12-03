import pytest

from app.evaluation import Decision, FlagState, evaluate


def test_an_enabled_flag_is_on():
    decision = evaluate(FlagState(key="new-checkout", enabled=True))

    assert decision == Decision(enabled=True, reason="flag_enabled")


def test_a_disabled_flag_is_off():
    decision = evaluate(FlagState(key="new-checkout", enabled=False))

    assert decision == Decision(enabled=False, reason="flag_disabled")


def test_an_unknown_flag_is_off():
    decision = evaluate(None)

    assert decision == Decision(enabled=False, reason="flag_not_found")


@pytest.mark.parametrize(
    "flag, group, expected",
    [
        (None, "staff", Decision(False, "flag_not_found")),
        (
            FlagState("checkout", False, "staff"),
            "staff",
            Decision(False, "flag_disabled"),
        ),
        (FlagState("checkout", False, "staff"), None, Decision(False, "flag_disabled")),
        (FlagState("checkout", True), "guest", Decision(True, "flag_enabled")),
        (FlagState("checkout", True, "staff"), "staff", Decision(True, "group_match")),
        (
            FlagState("checkout", True, "staff"),
            "guest",
            Decision(False, "group_mismatch"),
        ),
        (FlagState("checkout", True, "staff"), None, Decision(False, "group_missing")),
    ],
)
def test_group_targeting(flag, group, expected):
    assert evaluate(flag, group) == expected
