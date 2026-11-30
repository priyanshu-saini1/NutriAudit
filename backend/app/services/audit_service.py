"""
Audit service — orchestrates all five analyzers with AuditCache write-through.
Called by POST /api/v1/audit after product is fetched.
"""
from __future__ import annotations

import contextlib
import datetime
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.additive_detector import detect_additives
from app.ml.allergen_detector import detect_allergens
from app.ml.claim_validator import validate_claims
from app.ml.nova_classifier import classify_nova
from app.ml.product_reality import build_reality_summary
from app.ml.sugar_scanner import scan_sugars
from app.models.product import AuditCache, ProductCache
from app.models.schemas import AuditResult, MacroProfile
from app.services.cache import to_sanitized_product_detail

logger = logging.getLogger(__name__)
AUDIT_SCHEMA_VERSION = 4


def _is_audit_fresh(audit_created: datetime.datetime, product_cached: datetime.datetime) -> bool:
    a_ts = (
        audit_created
        if audit_created.tzinfo is not None
        else audit_created.replace(tzinfo=datetime.UTC)
    )
    p_ts = (
        product_cached
        if product_cached.tzinfo is not None
        else product_cached.replace(tzinfo=datetime.UTC)
    )
    return a_ts >= p_ts


async def run_audit(product: ProductCache, session: AsyncSession) -> AuditResult:
    """Return cached audit if current, otherwise compute, store in AuditCache, and return."""
    cached_row = (
        await session.execute(select(AuditCache).where(AuditCache.barcode == product.barcode))
    ).scalar_one_or_none()

    if (
        cached_row is not None
        and _is_audit_fresh(cached_row.created_at, product.cached_at)
        and isinstance(cached_row.audit_json, dict)
        and cached_row.audit_json.get("schema_version") == AUDIT_SCHEMA_VERSION
    ):
        return AuditResult.model_validate(cached_row.audit_json)

    sanitized_product = to_sanitized_product_detail(product)
    ingredients = sanitized_product.ingredients_text or ""
    product_name = sanitized_product.product_name
    nutriments = sanitized_product.nutriments or {}
    allergens_tags = sanitized_product.allergens_tags or []
    labels_tags = sanitized_product.labels_tags or []

    nova = classify_nova(ingredients, nutriments)
    sugars = scan_sugars(ingredients, nutriments)
    additives = detect_additives(ingredients)
    allergens = detect_allergens(ingredients, allergens_tags)
    claims = validate_claims(
        nutriments=nutriments,
        ingredients_text=ingredients,
        product_name=product_name,
        labels_tags=labels_tags,
    )
    macros = _build_macro_profile(nutriments)
    reality = build_reality_summary(
        product_name=product_name,
        category_tag=sanitized_product.category_tag,
        ingredients_text=ingredients,
        nutriments=nutriments,
        nova_group=nova.group,
        high_concern_additives=sum(1 for a in additives if a.concern == "high"),
        false_claims=sum(1 for c in claims if c.verdict == "FALSE"),
        labels_tags=labels_tags,
        analysis_tags=[],
    )

    # Persist derived NOVA group back to product_cache if unset
    if product.nova_group is None:
        product.nova_group = nova.group
        sanitized_product = sanitized_product.model_copy(update={"nova_group": nova.group})

    result = AuditResult(
        schema_version=AUDIT_SCHEMA_VERSION,
        product=sanitized_product,
        reality=reality,
        nova=nova,
        sugars=sugars,
        additives=additives,
        allergens=allergens,
        macros=macros,
        claims=claims,
        audit_confidence=round(nova.confidence, 3),
    )

    now = datetime.datetime.now(tz=datetime.UTC)
    payload = result.model_dump()
    if cached_row is not None:
        cached_row.audit_json = payload
        cached_row.created_at = now
    else:
        session.add(AuditCache(barcode=product.barcode, audit_json=payload, created_at=now))

    await session.commit()
    return result


def _build_macro_profile(nutriments: dict) -> MacroProfile:
    """Extract macro values from nutriments dict into MacroProfile schema."""

    def _get(key: str) -> float | None:
        val = nutriments.get(key)
        if val is None:
            return None
        with contextlib.suppress(TypeError, ValueError):
            return float(val)
        return None

    salt = _get("salt_100g")
    sodium_100g = _get("sodium_100g")
    sodium_mg = None
    if sodium_100g is not None:
        sodium_mg = round(sodium_100g * 1000, 1)
    elif salt is not None:
        sodium_mg = round(salt * 400, 1)

    return MacroProfile(
        energy_kcal=_get("energy-kcal_100g"),
        fat_g=_get("fat_100g"),
        saturated_fat_g=_get("saturated-fat_100g"),
        carbs_g=_get("carbohydrates_100g"),
        sugars_g=_get("sugars_100g"),
        fiber_g=_get("fiber_100g"),
        proteins_g=_get("proteins_100g"),
        salt_g=salt,
        sodium_mg=sodium_mg,
    )
