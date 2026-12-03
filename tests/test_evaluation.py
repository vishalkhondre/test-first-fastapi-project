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
