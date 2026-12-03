"""Decide whether a flag is on.

Nothing in this module touches the database or the web framework, so its tests need neither.
"""

from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True)
class FlagState:
    """What the decision needs to know about a flag."""

    key: str
    enabled: bool
    target_group: str | None = None
    rollout: int = 100


@dataclass(frozen=True)
class Decision:
    enabled: bool
    reason: str


def bucket(key: str, user_id: str) -> int:
    data = f"{key}:{user_id}".encode("utf-8")
    return int.from_bytes(sha256(data).digest(), "big") % 100


def evaluate(
    flag: FlagState | None, group: str | None = None, user_id: str | None = None
) -> Decision:
    if flag is None:
        return Decision(False, "flag_not_found")
    if not flag.enabled:
        return Decision(False, "flag_disabled")
    reason = "flag_enabled"
    if flag.target_group is not None:
        if group is None:
            return Decision(False, "group_missing")
        if group != flag.target_group:
            return Decision(False, "group_mismatch")
        reason = "group_match"
    if flag.rollout == 100:
        return Decision(True, reason)
    if flag.rollout == 0:
        return Decision(False, "rollout_out")
    if not user_id:
        return Decision(False, "user_missing")
    if bucket(flag.key, user_id) < flag.rollout:
        return Decision(True, "rollout_in")
    return Decision(False, "rollout_out")
