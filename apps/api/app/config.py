from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "P7 API"
    version: str = "0.1.0"
    environment: str = "development"

    database_url: str = "postgresql+asyncpg://p7:p7@localhost:5432/p7"
    redis_url: str = "redis://localhost:6379/0"
    meili_url: str = "http://localhost:7700"
    meili_master_key: str = "dev_master_key"
    meili_index: str = "places"
    photon_url: str = "http://localhost:2322"
    nominatim_url: str = "http://localhost:8080"
    user_agent: str = "P7/0.1 (+https://github.com/GhoshCodes201/P7)"
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
