import pytest

from app.evaluation import Decision, FlagState, bucket, evaluate


@pytest.mark.parametrize(
    "user, number", [("u45", 0), ("u3", 9), ("u24", 10), ("u93", 99)]
)
def test_known_buckets(user, number):
    assert bucket("checkout-demo", user) == number


@pytest.mark.parametrize(
    "percent, user, enabled, reason",
    [
        (0, "u45", False, "rollout_out"),
        (0, None, False, "rollout_out"),
        (1, "u45", True, "rollout_in"),
        (10, "u3", True, "rollout_in"),
        (10, "u24", False, "rollout_out"),
        (11, "u24", True, "rollout_in"),
        (99, "u93", False, "rollout_out"),
        (100, "u93", True, "flag_enabled"),
        (100, None, True, "flag_enabled"),
        (10, None, False, "user_missing"),
        (10, "", False, "user_missing"),
    ],
)
def test_rollout_boundaries(percent, user, enabled, reason):
    flag = FlagState("checkout-demo", True, rollout=percent)
    assert evaluate(flag, user_id=user) == Decision(enabled, reason)


def test_switch_wins_over_rollout():
    flag = FlagState("checkout-demo", False, rollout=10)
    assert evaluate(flag, user_id="u3") == Decision(False, "flag_disabled")
