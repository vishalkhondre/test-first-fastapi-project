"""Decide whether a flag is on.

Nothing in this module touches the database or the web framework, so its tests need neither.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FlagState:
    """What the decision needs to know about a flag."""

    key: str
    enabled: bool
    target_group: str | None = None


@dataclass(frozen=True)
class Decision:
    enabled: bool
    reason: str


def evaluate(flag: FlagState | None, group: str | None = None) -> Decision:
    if flag is None:
        return Decision(enabled=False, reason="flag_not_found")
    if not flag.enabled:
        return Decision(enabled=False, reason="flag_disabled")
    if flag.target_group is None:
        return Decision(enabled=True, reason="flag_enabled")
    if group is None:
        return Decision(enabled=False, reason="group_missing")
    if group != flag.target_group:
        return Decision(enabled=False, reason="group_mismatch")
    return Decision(enabled=True, reason="group_match")
