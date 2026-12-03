from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Settings read from environment variables, with defaults for local work."""

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/flagpost"


@lru_cache
def get_settings() -> Settings:
    return Settings()
