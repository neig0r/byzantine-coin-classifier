from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Nomisma Byzantium — Ancient & Byzantine Coin Classifier"
    default_provider: str = "demo"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    gemini_model: str = "gemini-2.5-flash"
    openai_model: str = "gpt-4.1"
    anthropic_model: str = "claude-sonnet-4-20250514"

    # Phase 2: eBay Browse API configuration
    ebay_client_id: str = ""
    ebay_client_secret: str = ""
    ebay_env: str = "production"  # "production" or "sandbox"
    ebay_marketplace_id: str = "EBAY_US"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    max_upload_mb: int = 20
    enable_nomisma_lookup: bool = True
    db_path: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def samples_dir(self) -> Path:
        return Path(__file__).resolve().parent / "samples"

    @property
    def resolved_db_path(self) -> Path:
        if self.db_path.strip():
            return Path(self.db_path).expanduser().resolve()
        return Path(__file__).resolve().parent.parent / "data" / "nomisma_checks.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
