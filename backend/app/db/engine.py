"""SQLAlchemy async engine factory — dialect-agnostic."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.config import get_settings


def build_engine(url_override: str | None = None) -> AsyncEngine:
    """Create an async SQLAlchemy engine configured for SQLite dev or PostgreSQL prod."""
    settings = get_settings()
    url = url_override or settings.effective_database_url

    if url.startswith("sqlite"):
        return create_async_engine(
            url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            echo=False,
        )

    # PostgreSQL — tight pool + disabled statement caches for Supabase/Neon PgBouncer
    return create_async_engine(
        url,
        connect_args={
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
        },
        pool_size=2,
        max_overflow=0,
        pool_pre_ping=True,
        echo=False,
    )


engine: AsyncEngine = build_engine()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)
