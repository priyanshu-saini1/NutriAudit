"""
Search endpoint — local product_cache first, live OFF fallback on explicit submit.

GET /api/v1/audit/search?q=<query>&page=<n>&live=<0|1>&force_live=<0|1>
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.limiter import limiter
from app.models.schemas import SearchResponse
from app.services.search_service import search_live_fallback, search_local

router = APIRouter()

LOCAL_MIN_RESULTS = 5


@router.get("/search", response_model=SearchResponse)
@limiter.limit("60/minute")
async def search_products(
    request: Request,  # noqa: ARG001
    session: Annotated[AsyncSession, Depends(get_session)],
    q: str = Query(..., min_length=1, max_length=100),
    page: int = Query(default=1, ge=1, le=50),
    live: int = Query(default=0, ge=0, le=1),
    force_live: int = Query(default=0, ge=0, le=1),
) -> SearchResponse:
    """
    Search products.
    - Keystrokes hit this with live=0 -> local product_cache only (no OFF API calls).
    - Explicit submit with live=1 -> OFF fallback if local results < 5.
    - Clicking 'Search Live' (force_live=1) -> runs OFF search even with >= 5 local matches.
    """
    cleaned_q = q.strip()
    if len(cleaned_q) < 2:
        raise HTTPException(status_code=422, detail="Search query must be at least 2 characters.")

    local_results = await search_local(cleaned_q, page, session)
    live_used = False

    if force_live == 1 or (live == 1 and len(local_results) < LOCAL_MIN_RESULTS):
        local_results = await search_live_fallback(cleaned_q, page, local_results, session)
        live_used = True

    return SearchResponse(
        results=local_results,
        total=len(local_results),
        page=page,
        from_cache=not live_used,
        live_fallback_used=live_used,
    )
