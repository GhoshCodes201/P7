from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://p7:p7@localhost:5432/p7"
    meili_url: str = "http://localhost:7700"
    meili_master_key: str = "dev_master_key"
    meili_index: str = "places"
    user_agent: str = "P7/0.1 (+https://github.com/GhoshCodes201/P7)"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
