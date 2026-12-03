from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# Lower-case letters, digits and hyphens; starts with a letter or digit.
KEY_PATTERN = r"^[a-z0-9][a-z0-9-]{1,63}$"


Rollout = Annotated[int, Field(strict=True, ge=0, le=100)]


class FlagCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=KEY_PATTERN, examples=["new-checkout"])
    description: str = ""
    enabled: bool = False
    rollout: Rollout = 100
    target_group: str | None = Field(default=None, pattern=KEY_PATTERN)


class FlagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    description: str
    enabled: bool
    created_at: datetime
    rollout: int
    target_group: str | None


class EvaluationRead(BaseModel):
    key: str
    enabled: bool
    reason: str


class FlagSwitch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = Field(strict=True)


class RolloutChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rollout: Rollout
