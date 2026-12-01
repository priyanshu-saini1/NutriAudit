"""
Audit endpoints — barcode analysis and manual label fallback.

POST /api/v1/audit
POST /api/v1/audit/manual
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.limiter import limiter
from app.models.schemas import AuditRequest, AuditResult, ManualAuditRequest
from app.services.audit_service import run_audit, run_manual_audit
from app.services.cache import get_or_fetch_product

router = APIRouter()


@router.post("", response_model=AuditResult)
@limiter.limit("20/minute")
async def audit_product(
    request: Request,  # noqa: ARG001
    body: AuditRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuditResult:
    product = await get_or_fetch_product(body.barcode, session)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"We couldn't find barcode {body.barcode} in our catalog or Open Food Facts. "
                "You can enter the ingredients or nutrition table manually instead."
            ),
        )

    has_ingredients = bool(product.ingredients_text and len(product.ingredients_text.strip()) >= 2)
    has_nutrition = bool(product.nutriments)
    if not has_ingredients and not has_nutrition:
        raise HTTPException(
            status_code=422,
            detail=(
                "This product record has neither ingredients nor nutrition numbers. "
                "Enter the ingredients from the physical pack manually to run an audit."
            ),
        )

    return await run_audit(product, session)


@router.post("/manual", response_model=AuditResult)
@limiter.limit("20/minute")
async def audit_manual_product(
    request: Request,  # noqa: ARG001
    body: ManualAuditRequest,
) -> AuditResult:
    has_ingredients = bool(body.ingredients_text and len(body.ingredients_text.strip()) >= 2)
    has_macro = any(
        val is not None
        for val in (
            body.energy_kcal,
            body.fat_g,
            body.saturated_fat_g,
            body.carbs_g,
            body.sugars_g,
            body.fiber_g,
            body.proteins_g,
            body.salt_g,
            body.sodium_mg,
        )
    )
    if not has_ingredients and not has_macro:
        raise HTTPException(
            status_code=422,
            detail="Please enter either an ingredients list or at least one nutrition value.",
        )

    return run_manual_audit(body)
