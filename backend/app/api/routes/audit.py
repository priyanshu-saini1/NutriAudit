"""
Audit endpoint — full analysis for a barcode.

POST /api/v1/audit
Body: { "barcode": "8901234567890" }
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.limiter import limiter
from app.models.schemas import AuditRequest, AuditResult
from app.services.audit_service import run_audit
from app.services.cache import get_or_fetch_product

router = APIRouter()


@router.post("", response_model=AuditResult)
@limiter.limit("20/minute")
async def audit_product(
    request: Request,  # noqa: ARG001
    body: AuditRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuditResult:
    """
    Run a full NutriAudit for a barcode.
    Returns NOVA, sugars, additives, allergens, macros, and claim flags.
    """
    product = await get_or_fetch_product(body.barcode, session)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail=f"Product {body.barcode} not found in local catalog or Open Food Facts.",
        )

    if not product.ingredients_text or len(product.ingredients_text.strip()) < 10:
        raise HTTPException(
            status_code=422,
            detail="Ingredient data not available for this product. Audit cannot be completed.",
        )

    return await run_audit(product, session)
