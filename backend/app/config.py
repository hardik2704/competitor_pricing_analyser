"""PriceWatch AI v2.0 — Application Configuration"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite+aiosqlite:///./pricewatch.db"

    # Qdrant
    qdrant_url: Optional[str] = None  # None = in-memory mode
    qdrant_api_key: Optional[str] = None

    # OpenAI (Phase 3+)
    openai_api_key: Optional[str] = None

    # Anthropic (Phase 2+)
    anthropic_api_key: Optional[str] = None

    # Redis (Phase 3+)
    redis_url: Optional[str] = None

    # App
    app_env: str = "development"
    app_secret_key: str = "dev-secret-key-change-in-prod"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Scraper
    scraper_headless: bool = True
    proxy_url: Optional[str] = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    @property
    def is_sqlite(self) -> bool:
        return "sqlite" in self.database_url

    class Config:
        env_file = (".env", "../.env")
        env_file_encoding = "utf-8"


settings = Settings()
