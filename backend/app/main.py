"""FastAPI application factory with lifespan context."""
from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import psutil
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import audit, barcode, health, search
from app.config import get_settings
from app.db.engine import engine
from app.limiter import limiter
from app.models.product import Base

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:  # noqa: ARG001
    """Startup: ensure tables exist cleanly and log memory ceiling. Shutdown: dispose engine."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    ram_mb = psutil.Process().memory_info().rss / 1024**2
    logger.info("NutriAudit started. RAM: %.1f MB", ram_mb)

    if ram_mb > 1500:
        logger.warning("RAM usage %.1f MB is approaching Vercel 2 GB limit!", ram_mb)

    yield

    await engine.dispose()
    logger.info("NutriAudit shut down cleanly.")


def create_app() -> FastAPI:
    """Construct configured FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title="NutriAudit API",
        version="1.0.0",
        description="India-first packaged food audit API",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.state.limiter = limiter
    application.add_exception_handler(
        RateLimitExceeded,
        _rate_limit_exceeded_handler,  # type: ignore[arg-type]
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Accept"],
    )

    application.include_router(health.router, prefix="/api/v1", tags=["health"])
    application.include_router(search.router, prefix="/api/v1/audit", tags=["search"])
    application.include_router(barcode.router, prefix="/api/v1/audit", tags=["barcode"])
    application.include_router(audit.router, prefix="/api/v1/audit", tags=["audit"])

    return application


app = create_app()
