"""
Reality summary engine:
- Beverage vs. Solid auto-detection (per 100ml vs per 100g)
- Unified traffic-light macro severities (UK FSA / FSSAI HFSS thresholds)
- Sugar teaspoon conversion (1 tsp = 4g sugar)
- Top 3 ingredients by weight (top-level bracket-aware splitting)
- FSSAI Veg / Non-Veg status classification
- Overall clinical verdict badge ('avoid' | 'limit' | 'clean')
"""
from __future__ import annotations

import contextlib
import re
from typing import Any, Literal

from app.ml.category_clf import BEVERAGE_CLF_CLASSES, SOLID_CLF_CLASSES, predict_category
from app.ml.ingredient_kb import split_top_ingredients
from app.models.schemas import RealitySummary

Severity = Literal["none", "medium", "high"]
Verdict = Literal["avoid", "limit", "clean"]
VegStatus = Literal["veg", "non_veg"]

_SOLID_EXCLUSIONS = re.compile(
    r"\b(?:powder|mix|granules|instant\s+mix|biscuit|cookie|cake|chocolate|candy|"
    r"ice[\s-]+cream|gelato|frozen|noodle|chips|wafer|bar|cereal|oats|jam|"
    r"sauce|ketchup|spread|butter|cheese|paneer|yogurt|curd|rusk|bread|flour|"
    r"beverage[\s-]+preparations)\b",
    re.IGNORECASE,
)

_BEVERAGE_TAGS = re.compile(
    r"\b(?:beverages?|fruit[-\s]juices?|fruit[-\s]drinks?|nectars?|sodas?|"
    r"carbonated[-\s]drinks?|soft[-\s]drinks?|energy[-\s]drinks?|iced[-\s]teas?|"
    r"lassi|buttermilk|chaas|coconut[-\s]water|sweetened[-\s]beverages?|drinks?|milkshakes?)\b",
    re.IGNORECASE,
)

_BEVERAGE_NAMES = re.compile(
    r"\b(?:juice|nectar|soda|cola|drink|beverage|frooti|maaza|slice|tropicana|"
    r"pepsi|coca[\s-]+cola|sprite|thums[\s-]+up|limca|mirinda|fanta|red[\s-]+bull|"
    r"lassi|chaas|buttermilk|milkshake|iced[\s-]+tea|lemonade|squash|sharbat|smoothie)\b",
    re.IGNORECASE,
)

_NON_VEG_PATTERN = re.compile(
    r"(?<!eggless\s)(?<!no\s)\b(?:"
    r"chicken|meat|beef|pork|mutton|lamb|ham|bacon|turkey|duck|"
    r"fish|salmon|tuna|anchov(?:y|ies)|cod|tilapia|basa|sardine|mackerel|"
    r"shrimp|prawn|crab|lobster|oyster|squid|octopus|"
    r"eggs?|egg\s+white|egg\s+yolk|egg\s+powder|albumin|"
    r"gelatine?|lard|tallow|suet|rennet|carmine|cochineal|bone\s+meal|"
    r"e120|ins\s*120|e441|e542"
    r")\b",
    re.IGNORECASE,
)

_AMBIGUOUS_ANIMAL_ADDITIVES = re.compile(
    r"\b(?:e471|e472|e631|e635|ins\s*471|ins\s*472|ins\s*631|ins\s*635)\b|"
    r"(?:emulsifiers?|flavour\s+enhancers?)\s*\([^)]*\b(?:471|472|631|635)\b[^)]*\)",
    re.IGNORECASE,
)


def parse_top_ingredients(ingredients_text: str, limit: int = 3) -> list[str]:
    """Return top `limit` ingredients in descending weight order using top-level splitting."""
    tokens, _ = split_top_ingredients(ingredients_text)
    return tokens[:limit]


def detect_is_beverage(
    product_name: str,
    category_tag: str | None,
    ingredients_text: str,
    nutriments: dict[str, Any],
) -> bool:
    """Return True when product is a ready-to-drink liquid beverage (per 100ml basis)."""
    combined_meta = f"{product_name} {category_tag or ''}"
    if _SOLID_EXCLUSIONS.search(combined_meta):
        return False

    if category_tag and _BEVERAGE_TAGS.search(category_tag):
        return True
    if product_name and _BEVERAGE_NAMES.search(product_name):
        return True

    # Consult 797k-sample category classifier when metadata tags are sparse or ambiguous
    predicted_cat = predict_category(product_name, ingredients_text)
    if predicted_cat in BEVERAGE_CLF_CLASSES:
        return True
    if predicted_cat in SOLID_CLF_CLASSES:
        return False

    # Final fallback heuristic for sparsely tagged Indian drinks
    top = parse_top_ingredients(ingredients_text, limit=1)
    first_ing = top[0].lower() if top else ""
    kcal = _safe_float(nutriments.get("energy-kcal_100g"))
    fat = _safe_float(nutriments.get("fat_100g"))
    has_drink_clue = any(
        kw in ingredients_text.lower() for kw in ("pulp", "concentrate", "carbonated water")
    )
    return (
        first_ing.startswith("water")
        and has_drink_clue
        and (kcal is None or kcal <= 95.0)
        and (fat is None or fat <= 1.0)
    )


def detect_veg_status(
    ingredients_text: str,
    labels_tags: list[str],
    analysis_tags: list[str],
) -> tuple[VegStatus, str | None]:
    """Determine FSSAI Veg vs Non-Veg indicator and any source ambiguity note."""
    all_tags = {t.lower() for t in (*labels_tags, *analysis_tags)}
    if "en:non-vegetarian" in all_tags or _NON_VEG_PATTERN.search(ingredients_text):
        return "non_veg", None

    if (
        "en:vegetarian" not in all_tags
        and "en:vegan" not in all_tags
        and _AMBIGUOUS_ANIMAL_ADDITIVES.search(ingredients_text)
    ):
        return "veg", "Check pack symbol (E471/E635 can occasionally be animal-derived)"

    return "veg", None


def compute_macro_severities(
    nutriments: dict[str, Any],
    is_beverage: bool,
) -> dict[str, Severity]:
    """
    Compute unified Green/Amber/Red thresholds matching Beverage (100ml) or Solid (100g) rules.
    Beverage thresholds are strict (Sugars >11.25g/100ml = high/red).
    """
    sugars = _safe_float(nutriments.get("sugars_100g"))
    fat = _safe_float(nutriments.get("fat_100g"))
    sat_fat = _safe_float(nutriments.get("saturated-fat_100g"))
    salt = _safe_float(nutriments.get("salt_100g"))
    sodium_raw = _safe_float(nutriments.get("sodium_100g"))
    sodium_mg = (
        sodium_raw * 1000.0
        if sodium_raw is not None
        else (salt * 400.0 if salt is not None else None)
    )

    if is_beverage:
        sugar_sev = _tier(sugars, medium_gt=2.5, high_gt=11.25)
        fat_sev = _tier(fat, medium_gt=1.5, high_gt=8.75)
        sat_fat_sev = _tier(sat_fat, medium_gt=0.75, high_gt=2.5)
        sodium_sev = _tier(sodium_mg, medium_gt=120.0, high_gt=300.0)
    else:
        sugar_sev = _tier(sugars, medium_gt=5.0, high_gt=22.5)
        fat_sev = _tier(fat, medium_gt=3.0, high_gt=17.5)
        sat_fat_sev = _tier(sat_fat, medium_gt=1.5, high_gt=5.0)
        sodium_sev = _tier(sodium_mg, medium_gt=120.0, high_gt=600.0)

    return {
        "sugar_severity": sugar_sev,
        "fat_severity": fat_sev,
        "sat_fat_severity": sat_fat_sev,
        "sodium_severity": sodium_sev,
    }


def build_reality_summary(
    *,
    product_name: str,
    category_tag: str | None,
    ingredients_text: str,
    nutriments: dict[str, Any],
    nova_group: int,
    high_concern_additives: int,
    false_claims: int,
    labels_tags: list[str],
    analysis_tags: list[str],
) -> RealitySummary:
    """Build complete RealitySummary object consumed by frontend top summary card."""
    is_beverage = detect_is_beverage(product_name, category_tag, ingredients_text, nutriments)
    unit_basis: Literal["100ml", "100g"] = "100ml" if is_beverage else "100g"
    severities = compute_macro_severities(nutriments, is_beverage)

    sugars = _safe_float(nutriments.get("sugars_100g"))
    sugar_tsp = round(sugars / 4.0, 1) if sugars is not None else None
    top_ingredients = parse_top_ingredients(ingredients_text, limit=3)
    veg_status, veg_note = detect_veg_status(ingredients_text, labels_tags, analysis_tags)

    verdict, label, summary_reason = _compute_verdict(
        nova_group=nova_group,
        high_concern_additives=high_concern_additives,
        false_claims=false_claims,
        severities=severities,
        is_beverage=is_beverage,
    )

    return RealitySummary(
        verdict=verdict,
        verdict_label=label,
        verdict_reason=summary_reason,
        is_beverage=is_beverage,
        unit_basis=unit_basis,
        sugar_teaspoons=sugar_tsp,
        sugar_severity=severities["sugar_severity"],
        fat_severity=severities["fat_severity"],
        sat_fat_severity=severities["sat_fat_severity"],
        sodium_severity=severities["sodium_severity"],
        top_ingredients=top_ingredients,
        veg_status=veg_status,
        veg_note=veg_note,
    )


def _compute_verdict(
    *,
    nova_group: int,
    high_concern_additives: int,
    false_claims: int,
    severities: dict[str, Severity],
    is_beverage: bool,
) -> tuple[Verdict, str, str]:
    reasons: list[str] = []
    if nova_group == 4:
        reasons.append("Ultra-processed (NOVA 4)")
    elif nova_group == 3:
        reasons.append("Processed (NOVA 3)")

    if high_concern_additives > 0:
        noun = "additive" if high_concern_additives == 1 else "additives"
        reasons.append(f"{high_concern_additives} high-concern {noun}")

    if severities["sugar_severity"] == "high":
        reasons.append("High liquid sugar" if is_beverage else "High sugar")
    if severities["sat_fat_severity"] == "high":
        reasons.append("High saturated fat")
    if severities["sodium_severity"] == "high":
        reasons.append("High sodium")
    if false_claims > 0:
        reasons.append("Misleading pack claim")

    # Evaluate HFSS risk nutrients (sugar, sat_fat, sodium) + extreme high total fat
    hfss_risks = (
        severities["sugar_severity"],
        severities["sat_fat_severity"],
        severities["sodium_severity"],
    )
    has_red = severities["fat_severity"] == "high" or any(s == "high" for s in hfss_risks)
    has_amber = any(s == "medium" for s in hfss_risks)

    if high_concern_additives > 0 or has_red or false_claims > 0:
        return "avoid", "High Concern — Avoid Daily Use", " · ".join(reasons) or "High risk profile"

    if nova_group >= 3 or has_amber:
        return "limit", "Moderate Concern — Limit Intake", " · ".join(reasons) or "Moderate levels"

    return "clean", "Minimally Processed — Clean Choice", "Whole/minimal ingredients, low risk"


def _tier(val: float | None, *, medium_gt: float, high_gt: float) -> Severity:
    if val is None:
        return "none"
    if val > high_gt:
        return "high"
    if val > medium_gt:
        return "medium"
    return "none"


def _safe_float(val: Any) -> float | None:
    if val is None:
        return None
    with contextlib.suppress(TypeError, ValueError):
        return float(val)
    return None
