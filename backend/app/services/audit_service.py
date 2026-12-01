"""
Audit service — orchestrates all analyzers with AuditCache write-through,
data-quality scoring, portion math (100g/ml, per serving, per pack),
category-matched alternatives, and manual label analysis.
"""
from __future__ import annotations

import contextlib
import datetime
import logging
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.additive_detector import scan_additives
from app.ml.allergen_detector import detect_allergen_details
from app.ml.claim_validator import compute_claim_audit_status, validate_claims
from app.ml.nova_classifier import classify_nova
from app.ml.product_reality import (
    build_reality_summary,
    compute_macro_severities,
    detect_is_beverage,
    sanitize_label_text,
)
from app.ml.sugar_scanner import scan_sugars
from app.models.product import AuditCache, ProductCache
from app.models.schemas import (
    AlternativeProduct,
    AuditResult,
    DataQualityInfo,
    MacroProfile,
    ManualAuditRequest,
    NutritionPortions,
    PortionProfile,
    ProductDetail,
)
from app.services.cache import parse_quantity_amount, to_sanitized_product_detail

logger = logging.getLogger(__name__)
AUDIT_SCHEMA_VERSION = 5

_UMBRELLA_ALT_TAGS = {
    "en:foods",
    "en:snacks",
    "en:beverages",
    "en:plant-based-foods",
    "en:plant-based-foods-and-beverages",
    "en:foods-and-beverages",
    "en:groceries",
    "en:dairies",
    "en:sweet-snacks",
    "en:salty-snacks",
    "en:unknown",
}

_SALT_INGREDIENT_RE = re.compile(
    r"\b(?:salt|sodium|brine|soy\s+sauce|namak|masala|seasoning)\b",
    re.IGNORECASE,
)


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


def _extract_analysis_tags(product: ProductCache, labels_tags: list[str]) -> list[str]:
    explicit = list(getattr(product, "analysis_tags", None) or [])
    if explicit:
        return explicit
    return [
        t
        for t in labels_tags
        if any(
            kw in t.lower()
            for kw in ("vegetarian", "vegan", "non-vegetarian", "palm-oil")
        )
    ]


def _safe_num(mapping: dict[str, Any] | None, key: str) -> float | None:
    if not mapping:
        return None
    val = mapping.get(key)
    if val is None:
        return None
    with contextlib.suppress(TypeError, ValueError):
        return float(val)
    return None


def _build_macro_profile(nutriments: dict[str, Any]) -> MacroProfile:
    """Extract per-100g/100ml macro values and track whether sodium came from salt * 400."""
    salt = _safe_num(nutriments, "salt_100g")
    sodium_100g = _safe_num(nutriments, "sodium_100g")
    sodium_mg: float | None = None
    sodium_is_estimated = False
    if sodium_100g is not None:
        sodium_mg = round(sodium_100g * 1000.0, 1)
    elif salt is not None:
        sodium_mg = round(salt * 400.0, 1)
        sodium_is_estimated = True

    return MacroProfile(
        energy_kcal=_safe_num(nutriments, "energy-kcal_100g"),
        fat_g=_safe_num(nutriments, "fat_100g"),
        saturated_fat_g=_safe_num(nutriments, "saturated-fat_100g"),
        carbs_g=_safe_num(nutriments, "carbohydrates_100g"),
        sugars_g=_safe_num(nutriments, "sugars_100g"),
        fiber_g=_safe_num(nutriments, "fiber_100g"),
        proteins_g=_safe_num(nutriments, "proteins_100g"),
        salt_g=salt,
        sodium_mg=sodium_mg,
        sodium_is_estimated=sodium_is_estimated,
    )


def _scale_portion(
    macros: MacroProfile,
    factor: float,
    label: str,
    amount_g_or_ml: float,
    estimated_from_100g: bool = True,
) -> PortionProfile:
    def _sc(v: float | None, decimals: int = 1) -> float | None:
        return round(v * factor, decimals) if v is not None else None

    sugars = _sc(macros.sugars_g)
    return PortionProfile(
        label=label,
        amount_g_or_ml=round(amount_g_or_ml, 1),
        energy_kcal=_sc(macros.energy_kcal, 0),
        fat_g=_sc(macros.fat_g),
        saturated_fat_g=_sc(macros.saturated_fat_g),
        carbs_g=_sc(macros.carbs_g),
        sugars_g=sugars,
        fiber_g=_sc(macros.fiber_g),
        proteins_g=_sc(macros.proteins_g),
        salt_g=_sc(macros.salt_g, 2),
        sodium_mg=_sc(macros.sodium_mg, 0),
        sugar_teaspoons=round(sugars / 4.0, 1) if sugars is not None else None,
        estimated_from_100g=estimated_from_100g,
    )


def _build_portions(
    macros: MacroProfile,
    unit_basis: str,
    product: ProductCache,
) -> NutritionPortions:
    per_100 = _scale_portion(
        macros,
        factor=1.0,
        label=f"Per {unit_basis}",
        amount_g_or_ml=100.0,
        estimated_from_100g=False,
    )

    serving_size_raw = getattr(product, "serving_size", None)
    serving_qty = getattr(product, "serving_quantity", None)
    serving_nutr = dict(getattr(product, "serving_nutriments", None) or {})
    unit_short = "ml" if unit_basis == "100ml" else "g"

    if serving_qty is None and serving_size_raw:
        serving_qty, _ = parse_quantity_amount(serving_size_raw)

    per_serving: PortionProfile | None = None
    serving_source = "unknown"

    if serving_nutr:
        salt_srv = _safe_num(serving_nutr, "salt_serving")
        sodium_srv = _safe_num(serving_nutr, "sodium_serving")
        sodium_mg_srv = (
            round(sodium_srv * 1000.0, 0)
            if sodium_srv is not None
            else (round(salt_srv * 400.0, 0) if salt_srv is not None else None)
        )
        sugars_srv = _safe_num(serving_nutr, "sugars_serving")
        srv_label = serving_size_raw or (
            f"{serving_qty:g}{unit_short}" if serving_qty is not None else "1 serving"
        )
        per_serving = PortionProfile(
            label=f"Per serving ({srv_label})",
            amount_g_or_ml=serving_qty,
            energy_kcal=_safe_num(serving_nutr, "energy-kcal_serving"),
            fat_g=_safe_num(serving_nutr, "fat_serving"),
            saturated_fat_g=_safe_num(serving_nutr, "saturated-fat_serving"),
            carbs_g=_safe_num(serving_nutr, "carbohydrates_serving"),
            sugars_g=round(sugars_srv, 1) if sugars_srv is not None else None,
            fiber_g=_safe_num(serving_nutr, "fiber_serving"),
            proteins_g=_safe_num(serving_nutr, "proteins_serving"),
            salt_g=salt_srv,
            sodium_mg=sodium_mg_srv,
            sugar_teaspoons=round(sugars_srv / 4.0, 1) if sugars_srv is not None else None,
            estimated_from_100g=False,
        )
        serving_source = "product_label"
    elif serving_qty is not None and 0 < serving_qty <= 2000:
        srv_label = serving_size_raw or f"{serving_qty:g}{unit_short}"
        per_serving = _scale_portion(
            macros,
            factor=serving_qty / 100.0,
            label=f"Per serving ({srv_label})",
            amount_g_or_ml=serving_qty,
            estimated_from_100g=True,
        )
        serving_source = "calculated_from_100g"
    else:
        srv_label = serving_size_raw

    pkg_qty_raw = getattr(product, "package_quantity", None)
    pkg_qty_g = getattr(product, "package_quantity_g", None)
    if pkg_qty_g is None and pkg_qty_raw:
        pkg_qty_g, _ = parse_quantity_amount(pkg_qty_raw)

    per_pack: PortionProfile | None = None
    if pkg_qty_g is not None and 0 < pkg_qty_g <= 5000:
        pack_label = pkg_qty_raw or f"{pkg_qty_g:g}{unit_short}"
        per_pack = _scale_portion(
            macros,
            factor=pkg_qty_g / 100.0,
            label=f"Whole pack ({pack_label})",
            amount_g_or_ml=pkg_qty_g,
            estimated_from_100g=True,
        )

    return NutritionPortions(
        per_100=per_100,
        per_serving=per_serving,
        per_pack=per_pack,
        serving_size_label=srv_label if serving_size_raw or serving_qty else None,
        serving_source=serving_source,
        package_size_label=pkg_qty_raw,
    )


def _assess_data_quality(
    *,
    ingredients_text: str,
    top_ingredients: list[str],
    macros: MacroProfile,
    nova_confidence: float,
) -> DataQualityInfo:
    has_ingredients = bool(ingredients_text and len(ingredients_text.strip()) >= 2)
    key_macros = [
        macros.energy_kcal,
        macros.fat_g,
        macros.saturated_fat_g,
        macros.carbs_g,
        macros.sugars_g,
        macros.proteins_g,
        macros.sodium_mg,
    ]
    present_count = sum(1 for v in key_macros if v is not None)
    has_nutrition = present_count >= 1
    warnings: list[str] = []
    score = nova_confidence if has_ingredients else 0.35
    is_partial = False

    if not has_ingredients:
        is_partial = True
        score = min(score, 0.35)
        warnings.append(
            "Ingredient list is missing — additive, allergen, and processing checks "
            "could not run."
        )

    if present_count == 0:
        is_partial = True
        score = min(score, 0.45)
        warnings.append(
            "Nutrition panel numbers are empty — sugar, saturated fat, and salt ratings "
            "could not be calculated."
        )
    elif present_count < 4:
        score = min(score, 0.72)
        warnings.append("Nutrition panel is partially incomplete on this crowd-sourced record.")

    # Catch crowd-sourced data contradictions or improbable outliers
    if (
        has_ingredients
        and len(top_ingredients) <= 2
        and not _SALT_INGREDIENT_RE.search(ingredients_text)
        and macros.sodium_mg is not None
        and macros.sodium_mg > 250.0
    ):
        score = min(score, 0.65)
        warnings.append(
            "Listed sodium/salt looks unusually high for a plain unsalted ingredient — "
            "verify on the pack label."
        )

    if (
        macros.sugars_g is not None
        and macros.carbs_g is not None
        and macros.sugars_g > macros.carbs_g + 0.5
    ):
        score = min(score, 0.65)
        warnings.append(
            "Crowd-sourced sugars exceed total carbohydrates — double-check the pack label."
        )

    if (
        macros.saturated_fat_g is not None
        and macros.fat_g is not None
        and macros.saturated_fat_g > macros.fat_g + 0.5
    ):
        score = min(score, 0.65)
        warnings.append(
            "Crowd-sourced saturated fat exceeds total fat — double-check the pack label."
        )

    if score >= 0.80:
        tier: str = "high"
        reason = "Backed by complete ingredient list and nutrition facts."
    elif score >= 0.50:
        tier = "medium"
        reason = warnings[0] if warnings else "Estimate from partial ingredient or model analysis."
    else:
        tier = "low"
        reason = (
            warnings[0]
            if warnings
            else "Missing key label data; add pack details manually for full results."
        )

    return DataQualityInfo(
        confidence_tier=tier,  # type: ignore[arg-type]
        confidence_score=round(score, 3),
        reason=reason,
        has_ingredients=has_ingredients,
        has_nutrition=has_nutrition,
        warnings=warnings,
        is_partial=is_partial,
    )


async def _find_better_alternatives(
    product: ProductCache,
    current_verdict: str,
    current_sugars: float | None,
    session: AsyncSession,
) -> list[AlternativeProduct]:
    """Query same specific category in local product_cache for >=2 cleaner alternatives."""
    if current_verdict == "clean" or not product.category_tag:
        return []

    raw_tags = [t.strip() for t in product.category_tag.split(",") if t.strip()]
    specific_tags = [t for t in raw_tags if t.lower() not in _UMBRELLA_ALT_TAGS]
    if not specific_tags:
        return []

    target_tag = specific_tags[-1]
    try:
        rows = (
            await session.execute(
                select(ProductCache)
                .where(
                    ProductCache.barcode != product.barcode,
                    ProductCache.category_tag.ilike(f"%{target_tag}%"),
                    ProductCache.ingredients_text.is_not(None),
                )
                .limit(35)
            )
        ).scalars().all()
    except Exception:
        logger.debug("Alternative lookup skipped for %s", product.barcode, exc_info=True)
        return []

    verdict_rank = {"clean": 0, "limit": 1, "avoid": 2}
    current_rank = verdict_rank.get(current_verdict, 2)
    scored: list[tuple[tuple[int, float, int], AlternativeProduct]] = []

    for cand in rows:
        ing = cand.ingredients_text or ""
        nutr = cand.nutriments or {}
        if len(ing.strip()) < 3 or not nutr:
            continue
        cand_sugars = _safe_num(nutr, "sugars_100g")
        if cand_sugars is None and _safe_num(nutr, "fat_100g") is None:
            continue
        is_bev = detect_is_beverage(cand.product_name, cand.category_tag, ing, nutr)
        sev = compute_macro_severities(nutr, is_bev)
        additives = scan_additives(ing).entries
        high_add = sum(1 for a in additives if a.concern == "high")
        has_red = any(s == "high" for s in sev.values())
        cand_nova = cand.nova_group or 4

        if high_add > 0 or has_red:
            cand_verdict = "avoid"
            cand_label = "High Concern"
        elif cand_nova >= 3 or any(s == "medium" for s in sev.values()):
            cand_verdict = "limit"
            cand_label = "Moderate Concern"
        else:
            cand_verdict = "clean"
            cand_label = "Clean Choice"

        cand_rank = verdict_rank[cand_verdict]
        better_sugar = (
            current_sugars is not None
            and cand_sugars is not None
            and cand_sugars <= current_sugars * 0.7
        )

        if cand_rank > current_rank:
            continue
        if cand_rank == current_rank and not better_sugar:
            continue

        reasons: list[str] = []
        if cand_rank < current_rank:
            reasons.append(f"Rated {cand_label.lower()}")
        if high_add == 0 and len(additives) <= 1:
            reasons.append("fewer additives")
        if better_sugar and cand_sugars is not None:
            reasons.append(f"{cand_sugars:.1f}g sugar/100{'ml' if is_bev else 'g'}")
        if cand.nova_group and cand.nova_group <= 3:
            reasons.append(f"NOVA {cand.nova_group}")

        sort_key = (
            cand_rank,
            cand_sugars if cand_sugars is not None else 999.0,
            len(additives),
        )
        scored.append(
            (
                sort_key,
                AlternativeProduct(
                    barcode=cand.barcode,
                    product_name=sanitize_label_text(cand.product_name),
                    brands=sanitize_label_text(cand.brands) if cand.brands else None,
                    verdict=cand_verdict,
                    verdict_label=cand_label,
                    nova_group=cand.nova_group,
                    sugars_g=round(cand_sugars, 1) if cand_sugars is not None else None,
                    reason=", ".join(reasons[:2]).capitalize() or "Cleaner category match",
                ),
            )
        )

    scored.sort(key=lambda item: item[0])
    results = [item[1] for item in scored[:3]]
    return results if len(results) >= 2 else []


def analyze_product_record(
    product: ProductCache,
    sanitized_product: ProductDetail,
    better_alternatives: list[AlternativeProduct] | None = None,
) -> AuditResult:
    """Shared deterministic pipeline converting a product record into AuditResult."""
    ingredients = sanitized_product.ingredients_text or ""
    product_name = sanitized_product.product_name
    nutriments = sanitized_product.nutriments or {}
    allergens_tags = sanitized_product.allergens_tags or []
    labels_tags = sanitized_product.labels_tags or []
    analysis_tags = _extract_analysis_tags(product, labels_tags)

    has_ingredients = bool(ingredients and len(ingredients.strip()) >= 2)
    nova = classify_nova(ingredients, nutriments)
    sugars = scan_sugars(ingredients, nutriments)
    additive_scan = scan_additives(ingredients)
    additives = additive_scan.entries
    confirmed_allergens, may_contain_allergens = detect_allergen_details(
        ingredients,
        allergens_tags,
        additive_codes=[a.ins for a in additives],
    )
    claims = validate_claims(
        nutriments=nutriments,
        ingredients_text=ingredients,
        product_name=product_name,
        labels_tags=labels_tags,
    )
    claim_audit_status = compute_claim_audit_status(claims, ingredients, nutriments)
    macros = _build_macro_profile(nutriments)

    has_added_sugar = any(s.term != "lactose" for s in sugars.sources_found)
    reality = build_reality_summary(
        product_name=product_name,
        category_tag=sanitized_product.category_tag,
        ingredients_text=ingredients,
        nutriments=nutriments,
        nova_group=nova.group,
        high_concern_additives=sum(1 for a in additives if a.concern == "high"),
        false_claims=sum(1 for c in claims if c.verdict == "FALSE"),
        labels_tags=labels_tags,
        analysis_tags=analysis_tags,
        additives=additives,
        sodium_is_estimated=macros.sodium_is_estimated,
        has_added_sugar_ingredients=has_added_sugar,
    )

    portions = _build_portions(macros, reality.unit_basis, product)
    data_quality = _assess_data_quality(
        ingredients_text=ingredients,
        top_ingredients=reality.top_ingredients,
        macros=macros,
        nova_confidence=nova.confidence,
    )

    if not has_ingredients:
        nova = nova.model_copy(
            update={
                "confidence": 0.35,
                "evidence": [
                    "Ingredient list missing on pack record — processing tier cannot be confirmed"
                ],
            }
        )

    return AuditResult(
        schema_version=AUDIT_SCHEMA_VERSION,
        product=sanitized_product,
        reality=reality,
        nova=nova,
        sugars=sugars,
        additives=additives,
        additive_summary=additive_scan.summary,
        allergens=confirmed_allergens,
        may_contain_allergens=may_contain_allergens,
        macros=macros,
        portions=portions,
        claims=claims,
        claim_audit_status=claim_audit_status,
        data_quality=data_quality,
        better_alternatives=better_alternatives or [],
        audit_confidence=data_quality.confidence_score,
    )


async def run_audit(product: ProductCache, session: AsyncSession) -> AuditResult:
    """Return cached v5 audit if current, otherwise compute, store in AuditCache, and return."""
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
    prelim = analyze_product_record(product, sanitized_product)
    alternatives = await _find_better_alternatives(
        product=product,
        current_verdict=prelim.reality.verdict,
        current_sugars=prelim.macros.sugars_g,
        session=session,
    )
    if alternatives:
        result = prelim.model_copy(update={"better_alternatives": alternatives})
    else:
        result = prelim

    if product.nova_group is None and prelim.data_quality.has_ingredients:
        product.nova_group = result.nova.group
        result = result.model_copy(
            update={"product": result.product.model_copy(update={"nova_group": result.nova.group})}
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


def run_manual_audit(body: ManualAuditRequest) -> AuditResult:
    """Evaluate user-entered ingredients and nutrition without persisting a fake DB barcode."""
    nutriments: dict[str, Any] = {}
    if body.energy_kcal is not None:
        nutriments["energy-kcal_100g"] = body.energy_kcal
    if body.fat_g is not None:
        nutriments["fat_100g"] = body.fat_g
    if body.saturated_fat_g is not None:
        nutriments["saturated-fat_100g"] = body.saturated_fat_g
    if body.carbs_g is not None:
        nutriments["carbohydrates_100g"] = body.carbs_g
    if body.sugars_g is not None:
        nutriments["sugars_100g"] = body.sugars_g
    if body.fiber_g is not None:
        nutriments["fiber_100g"] = body.fiber_g
    if body.proteins_g is not None:
        nutriments["proteins_100g"] = body.proteins_g
    if body.salt_g is not None:
        nutriments["salt_100g"] = body.salt_g
    if body.sodium_mg is not None:
        nutriments["sodium_100g"] = round(body.sodium_mg / 1000.0, 4)

    serving_qty, _ = parse_quantity_amount(body.serving_size)
    clean_ing = sanitize_label_text(body.ingredients_text) if body.ingredients_text else None
    category_hint = "en:beverages" if body.is_beverage else None

    synthetic = ProductCache(
        barcode="manual",
        product_name=sanitize_label_text(body.product_name) or "Custom Product",
        brands=sanitize_label_text(body.brands) if body.brands else None,
        ingredients_text=clean_ing or None,
        category_tag=category_hint,
        nutriments=nutriments,
        allergens_tags=[],
        labels_tags=[],
        analysis_tags=[],
        serving_size=sanitize_label_text(body.serving_size) if body.serving_size else None,
        serving_quantity=serving_qty,
        source="manual",
    )
    sanitized_detail = to_sanitized_product_detail(synthetic)
    return analyze_product_record(synthetic, sanitized_detail)
