"""Application settings — loaded once at startup via pydantic-settings."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _default_database_url() -> str:
    """Use writable /tmp SQLite fallback when running on Vercel without DATABASE_URL."""
    if os.getenv("VERCEL"):
        return "sqlite+aiosqlite:////tmp/nutriaudit_dev.db"
    return f"sqlite+aiosqlite:///{(BACKEND_DIR / 'nutriaudit_dev.db').as_posix()}"


def normalize_async_database_url(url: str) -> str:
    """
    Ensure DATABASE_URL uses an async driver and asyncpg-compatible query params.
    Handles postgres:// or postgresql:// strings provided by Neon/Supabase/Vercel.
    """
    normalized = url.strip()
    if normalized.startswith("postgres://"):
        normalized = "postgresql+asyncpg://" + normalized[len("postgres://") :]
    elif normalized.startswith("postgresql://"):
        normalized = "postgresql+asyncpg://" + normalized[len("postgresql://") :]

    if normalized.startswith("postgresql+asyncpg://"):
        parts = urlsplit(normalized)
        query_items = []
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            if key == "sslmode":
                ssl_val = (
                    "require" if value in {"require", "verify-full", "verify-ca"} else value
                )
                query_items.append(("ssl", ssl_val))
            elif key == "channel_binding":
                continue
            else:
                query_items.append((key, value))
        normalized = urlunsplit(
            (parts.scheme, parts.netloc, parts.path, urlencode(query_items), parts.fragment)
        )

    return normalized


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default_factory=_default_database_url,
        description="SQLAlchemy async database URL",
    )

    # CORS (comma-separated allowed origins supported)
    frontend_url: str = Field(default="http://localhost:5173")

    # Open Food Facts
    off_user_agent: str = Field(default="NutriAudit/1.0 (contact@nutriaudit.app)")
    off_india_base_url: str = Field(default="https://in.openfoodfacts.org")
    off_world_base_url: str = Field(default="https://world.openfoodfacts.org")

    # Rate limits (requests per minute)
    off_search_rpm: int = Field(default=10)
    off_product_rpm: int = Field(default=15)

    # Seed CSV
    india_seed_csv_path: str = Field(default="backend/data/india_seed.csv")

    @property
    def effective_database_url(self) -> str:
        return normalize_async_database_url(self.database_url)

    @property
    def is_postgres(self) -> bool:
        return self.effective_database_url.startswith("postgresql")

    @property
    def is_sqlite(self) -> bool:
        return self.effective_database_url.startswith("sqlite")

    @property
    def cors_origins(self) -> list[str]:
        configured = [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]
        vercel_hosts = [
            f"https://{host.strip()}"
            for key in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")
            if (host := os.getenv(key)) and host.strip()
        ]
        defaults = ["http://localhost:5173", "http://127.0.0.1:5173"]
        return list(dict.fromkeys([*configured, *vercel_hosts, *defaults]))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
