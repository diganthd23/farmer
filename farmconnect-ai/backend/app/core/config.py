"""Application configuration loaded strictly from environment variables."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FarmConnect AI"
    app_env: str = "development"
    # Primary production/Docker DB is PostgreSQL; local dev falls back to SQLite if unset.
    database_url: str = "sqlite:///./farmconnect_dev.db"

    jwt_secret_key: str = "change-me-in-production-use-32-plus-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 14

    dev_mock_otp: bool = True
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    voice_stt_provider: str = "browser"
    llm_provider: str = ""
    llm_api_key: str = ""
    sms_provider: str = "mock"
    whatsapp_provider: str = "mock"
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"
    data_retention_days: int = 365

    @field_validator("database_url", mode="after")
    @classmethod
    def _normalize_postgres_driver(cls, v: str) -> str:
        # Cloud providers (Render/Railway/Heroku) emit postgres:// or postgresql://;
        # force psycopg v3 driver since psycopg[binary] is installed.
        if v.startswith("postgres://"):
            return "postgresql+psycopg://" + v[len("postgres://") :]
        if v.startswith("postgresql://"):
            return "postgresql+psycopg://" + v[len("postgresql://") :]
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
