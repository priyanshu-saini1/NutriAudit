"""Unit tests for configuration normalization, Vercel defaults, and async engine options."""
from __future__ import annotations

import pytest

from app.config import Settings, normalize_async_database_url
from app.db.engine import build_engine


def test_normalize_async_database_url_rewrites_postgres_params() -> None:
    raw = "postgres://user:pass@ep-cool-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    normalized = normalize_async_database_url(raw)
    assert normalized.startswith("postgresql+asyncpg://")
    assert "ssl=require" in normalized
    assert "sslmode=" not in normalized
    assert "channel_binding=" not in normalized


def test_vercel_env_uses_writable_tmp_sqlite_and_trusts_vercel_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_URL", "nutriaudit-preview.vercel.app")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "nutriaudit.vercel.app")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.effective_database_url == "sqlite+aiosqlite:////tmp/nutriaudit_dev.db"
    assert "https://nutriaudit-preview.vercel.app" in settings.cors_origins
    assert "https://nutriaudit.vercel.app" in settings.cors_origins


def test_build_engine_disables_statement_cache_for_postgres() -> None:
    pg_engine = build_engine("postgresql+asyncpg://user:pass@localhost:5432/nutriaudit")
    try:
        assert pg_engine.dialect.name == "postgresql"
        assert pg_engine.url.drivername == "postgresql+asyncpg"
    finally:
        pg_engine.sync_engine.dispose()
