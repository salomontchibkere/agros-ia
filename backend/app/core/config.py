"""Configuration centralisée AGROSMART AI (Section 27, 33, 38)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "AGROSMART AI"
    api_prefix: str = "/api/v1"
    default_country_code: str = "TD"
    default_timezone: str = "Africa/Ndjamena"

    database_url: str = "sqlite+pysqlite:///./agrosmart_dev.db"

    jwt_secret_key: str = "CHANGE_ME_DEV_SECRET_AT_LEAST_32_CHARS_LONG"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14

    media_storage_backend: str = "local_private"
    media_local_dir: str = "./local_media_storage"
    media_max_bytes: int = 2_097_152  # 2 Mo max serveur
    media_signed_url_ttl_seconds: int = 300

    weather_provider: str = "open_meteo"
    weather_cache_ttl_hours: int = 3
    weather_stale_max_hours: int = 48

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Module IA strictement désactivé en MVP v1 (Phase 6 uniquement après validation locale)
    ai_preanalysis_enabled: bool = False

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret_length(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("JWT_SECRET_KEY doit contenir au moins 32 caractères.")
        return v

    def assert_production_safety(self) -> None:
        if self.app_env.lower() == "production":
            if self.jwt_secret_key.startswith("CHANGE_ME"):
                raise RuntimeError("JWT_SECRET_KEY par défaut interdit en production.")
            if self.database_url.startswith("sqlite"):
                raise RuntimeError("SQLite interdit en production ; utiliser PostgreSQL.")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def media_root_path(self) -> Path:
        return Path(self.media_local_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.assert_production_safety()
    return settings

