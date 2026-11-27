"""Health check endpoint — warm-up probe and RAM monitor for Vercel Functions."""
from __future__ import annotations

import psutil
from fastapi import APIRouter, Request

from app.config import get_settings
from app.models.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:  # noqa: ARG001
    settings = get_settings()
    ram_mb = psutil.Process().memory_info().rss / 1024**2
    db_dialect = "postgresql" if settings.is_postgres else "sqlite"
    return HealthResponse(
        status="ok",
        ram_mb=round(ram_mb, 1),
        database=db_dialect,
    )
