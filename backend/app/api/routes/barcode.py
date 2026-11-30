"""
Barcode lookup endpoint — 3-step India-first waterfall.

GET /api/v1/audit/barcode/{code}
"""
from __future__ import annotations

import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.limiter import limiter
from app.models.schemas import ProductDetail
from app.services.cache import get_or_fetch_product, to_sanitized_product_detail

router = APIRouter()

_BARCODE_RE = re.compile(r"^\d{8,14}$")


@router.get("/barcode/{code}", response_model=ProductDetail)
@limiter.limit("30/minute")
async def lookup_barcode(
    request: Request,  # noqa: ARG001
    code: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProductDetail:
    """
    Look up a product by barcode.
    Waterfall: local product_cache -> in.openfoodfacts.org -> world.openfoodfacts.org
    """
    if not _BARCODE_RE.fullmatch(code):
        raise HTTPException(status_code=422, detail="Barcode must be 8-14 digits.")

    product = await get_or_fetch_product(code, session)
    if product is None:
        raise HTTPException(
            status_code=404,
            detail=f"Product with barcode {code} not found in local cache or Open Food Facts.",
        )

    return to_sanitized_product_detail(product)
