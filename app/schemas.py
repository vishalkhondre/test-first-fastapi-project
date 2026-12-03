from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# Lower-case letters, digits and hyphens; starts with a letter or digit.
KEY_PATTERN = r"^[a-z0-9][a-z0-9-]{1,63}$"


class FlagCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=KEY_PATTERN, examples=["new-checkout"])
    description: str = ""
    enabled: bool = False
    target_group: str | None = Field(default=None, pattern=KEY_PATTERN)


class FlagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    description: str
    enabled: bool
    created_at: datetime
    target_group: str | None


class EvaluationRead(BaseModel):
    key: str
    enabled: bool
    reason: str


class FlagSwitch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = Field(strict=True)
