"""
Front-of-pack marketing claim validator.
Detects claims made in product_name and OFF labels_tags, then verifies each claim
against nutriments and ingredients_text (FSSAI Labelling & Display 2020 + EU FIC 1169/2011).
"""
from __future__ import annotations

import contextlib
import re
from typing import Any, Literal

from app.ml.additive_detector import detect_additives
from app.ml.sugar_scanner import scan_sugars
from app.models.schemas import ClaimResult

ClaimAuditStatus = Literal["checked", "none_detected", "unavailable"]

_CLAIM_SIGNALS: list[tuple[str, re.Pattern[str], set[str]]] = [
    (
        "no_added_sugar",
        re.compile(r"\bno\s+added\s+sugar|unsweetened\b", re.IGNORECASE),
        {"en:no-added-sugar", "en:no-sugar-added"},
    ),
    (
        "sugar_free",
        re.compile(
            r"\bsugar[\s-]+free\b|\bzero\s+sugar\b|\bno\s+sugar\b|"
            r"\b(?:cola|coke|pepsi|sprite|fanta|thums|soda|drink|beverage)\s+zero\b|"
            r"\bzero\b(?!\s*(?:trans|fat|cholesterol|preservatives?|additives?|gluten|calories?|kcal|salt|sodium))",
            re.IGNORECASE,
        ),
        {"en:sugar-free", "en:zero-sugar"},
    ),
    (
        "low_fat",
        re.compile(r"\blow[\s-]+fat|lite\b|light\b|baked\b", re.IGNORECASE),
        {"en:low-fat", "en:reduced-fat"},
    ),
    (
        "fat_free",
        re.compile(r"\bfat[\s-]+free|zero\s+fat\b", re.IGNORECASE),
        {"en:fat-free"},
    ),
    (
        "high_protein",
        re.compile(r"\bhigh[\s-]+protein|protein[\s-]+rich\b", re.IGNORECASE),
        {"en:high-protein", "en:source-of-protein"},
    ),
    (
        "low_sodium",
        re.compile(r"\blow[\s-]+sodium|low[\s-]+salt\b", re.IGNORECASE),
        {"en:low-sodium", "en:low-salt"},
    ),
    (
        "low_calorie",
        re.compile(
            r"\blow[\s-]+calorie|zero\s+cal|\bdiet\s+(?:cola|coke|pepsi|soda|drink)\b",
            re.IGNORECASE,
        ),
        {"en:low-calorie"},
    ),
    (
        "natural",
        re.compile(r"\b100%\s*natural|\bnatural\b|\bpure\b", re.IGNORECASE),
        {"en:natural", "en:no-artificial-flavors", "en:no-artificial-colors"},
    ),
    (
        "whole_grain",
        re.compile(
            r"\bwhole[\s-]+grain|\bwhole[\s-]+wheat|\bmultigrain|\bdigestive\b",
            re.IGNORECASE,
        ),
        {"en:whole-grain", "en:high-fiber"},
    ),
]


def compute_claim_audit_status(
    claims: list[ClaimResult],
    ingredients_text: str | None,
    nutriments: dict[str, Any] | None,
) -> ClaimAuditStatus:
    """Classify the explicit state for the Front-of-Pack Claim Audit card."""
    if claims:
        return "checked"
    has_ingredients = bool(ingredients_text and len(ingredients_text.strip()) >= 3)
    has_nutriments = bool(nutriments)
    if not has_ingredients and not has_nutriments:
        return "unavailable"
    return "none_detected"


def validate_claims(
    nutriments: dict[str, Any],
    ingredients_text: str = "",
    product_name: str = "",
    labels_tags: list[str] | None = None,
) -> list[ClaimResult]:
    """Detect front-of-pack claims present on product and cross-verify against nutrition truth."""
    normalized_labels = {tag.lower() for tag in (labels_tags or [])}
    detected_keys: set[str] = set()

    for key, pattern, tag_set in _CLAIM_SIGNALS:
        if (product_name and pattern.search(product_name)) or (normalized_labels & tag_set):
            detected_keys.add(key)

    validators = {
        "low_fat": _check_low_fat,
        "fat_free": _check_fat_free,
        "no_added_sugar": _check_no_added_sugar,
        "sugar_free": _check_sugar_free,
        "high_protein": _check_high_protein,
        "low_sodium": _check_low_sodium,
        "low_calorie": _check_low_calorie,
        "natural": _check_natural,
        "whole_grain": _check_whole_grain,
    }

    results: list[ClaimResult] = []
    for key, validator in validators.items():
        if key in detected_keys:
            res = validator(nutriments, ingredients_text)
            if res is not None:
                results.append(res)
    return results


def _get(nutriments: dict[str, Any], key: str) -> float | None:
    val = nutriments.get(key)
    if val is None:
        return None
    with contextlib.suppress(TypeError, ValueError):
        return float(val)
    return None


def _check_low_fat(n: dict[str, Any], _: str) -> ClaimResult:
    fat = _get(n, "fat_100g")
    if fat is None:
        return ClaimResult(
            claim="Low Fat",
            verdict="UNVERIFIABLE",
            reason="Fat per 100g nutrition data is missing, so we cannot verify this claim.",
        )
    threshold = 3.0
    verdict = "TRUE" if fat <= threshold else "FALSE"
    reason = (
        f"Fat content is {fat:.1f}g per 100g — meets the ≤{threshold}g/100g low-fat rule."
        if verdict == "TRUE"
        else f"Fat content is {fat:.1f}g per 100g, exceeding the ≤{threshold}g/100g low-fat limit."
    )
    return ClaimResult(claim="Low Fat", verdict=verdict, reason=reason)


def _check_fat_free(n: dict[str, Any], _: str) -> ClaimResult:
    fat = _get(n, "fat_100g")
    if fat is None:
        return ClaimResult(
            claim="Fat Free",
            verdict="UNVERIFIABLE",
            reason="Fat per 100g nutrition data is missing, so we cannot verify this claim.",
        )
    threshold = 0.5
    verdict = "TRUE" if fat <= threshold else "FALSE"
    reason = (
        f"Fat content is {fat:.1f}g per 100g — meets ≤{threshold}g/100g limit."
        if verdict == "TRUE"
        else f"Fat content is {fat:.1f}g per 100g, exceeding the ≤{threshold}g/100g Fat Free limit."
    )
    return ClaimResult(claim="Fat Free", verdict=verdict, reason=reason)


def _check_no_added_sugar(n: dict[str, Any], ingredients_text: str) -> ClaimResult:
    sugar_scan = scan_sugars(ingredients_text, n)
    sugars = sugar_scan.total_g
    added = [s.term for s in sugar_scan.sources_found if s.term != "lactose"]
    if sugar_scan.aliases_found and any(a != "lactose" for a in sugar_scan.aliases_found):
        listed = ", ".join([a for a in sugar_scan.aliases_found if a != "lactose"][:3])
        return ClaimResult(
            claim="No Added Sugar",
            verdict="FALSE",
            reason=f"Added sweetening agents found in ingredients: {listed}.",
        )
    if sugar_scan.plain_sugars:
        listed = ", ".join(sugar_scan.plain_sugars[:2])
        return ClaimResult(
            claim="No Added Sugar",
            verdict="FALSE",
            reason=f"Added sugar listed in ingredients ({listed}).",
        )
    if sugars is None:
        return ClaimResult(
            claim="No Added Sugar",
            verdict="UNVERIFIABLE",
            reason=(
                "Sugars per 100g/ml data is missing, so we cannot confirm the nutrition panel "
                "matches."
            ),
        )
    if sugars > 0.5 and added:
        return ClaimResult(
            claim="No Added Sugar",
            verdict="FALSE",
            reason=f"Added sugar present with {sugars:.1f}g/100g total sugars.",
        )
    return ClaimResult(
        claim="No Added Sugar",
        verdict="TRUE" if sugars <= 5.0 else "UNVERIFIABLE",
        reason=f"Total sugars {sugars:.1f}g/100g with no listed added sugar ingredients.",
    )


def _find_sugar_replacements(ingredients_text: str) -> list[str]:
    if not ingredients_text:
        return []
    substitutes: list[str] = []
    polyol_re = re.compile(r"\b(maltitol|sorbitol|xylitol|erythritol|isomalt|lactitol)\b", re.I)
    for m in polyol_re.finditer(ingredients_text):
        substitutes.append(f"{m.group(1).capitalize()} (sugar alcohol)")
    for additive in detect_additives(ingredients_text):
        if "sweetener" in additive.function.lower():
            label = f"{additive.name} ({additive.ins})"
            if not any(additive.name.split()[0].lower() in s.lower() for s in substitutes):
                substitutes.append(label)
    return list(dict.fromkeys(substitutes))[:3]


def _check_sugar_free(n: dict[str, Any], ingredients_text: str) -> ClaimResult:
    sugars = _get(n, "sugars_100g")
    substitutes = _find_sugar_replacements(ingredients_text)
    if sugars is None:
        sub_note = f" Ingredients use {', '.join(substitutes)}." if substitutes else ""
        return ClaimResult(
            claim="Sugar Free",
            verdict="UNVERIFIABLE",
            reason=(
                "Sugars per 100g/ml nutrition data is missing, so the claim cannot be verified "
                f"against label numbers.{sub_note}"
            ),
        )
    threshold = 0.5
    verdict = "TRUE" if sugars <= threshold else "FALSE"
    if verdict == "TRUE":
        if substitutes:
            sub_str = ", ".join(substitutes)
            has_polyol = any("sugar alcohol" in s for s in substitutes)
            polyol_note = (
                " Note: sugar alcohols like maltitol still carry calories and can upset "
                "digestion in large servings."
                if has_polyol
                else ""
            )
            reason = (
                f"Sugars are {sugars:.1f}g/100g (meets ≤{threshold}g/100g rule); "
                f"sweetened with {sub_str}.{polyol_note}"
            )
        else:
            reason = f"Sugars content is {sugars:.1f}g/100g — meets ≤{threshold}g/100g limit."
    else:
        reason = (
            f"Sugars content is {sugars:.1f}g/100g, exceeding the ≤{threshold}g/100g "
            "Sugar Free limit."
        )
    return ClaimResult(claim="Sugar Free", verdict=verdict, reason=reason)


def _check_high_protein(n: dict[str, Any], _: str) -> ClaimResult:
    proteins = _get(n, "proteins_100g")
    energy = _get(n, "energy-kcal_100g")
    if proteins is None or energy is None or energy <= 0:
        return ClaimResult(
            claim="High Protein",
            verdict="UNVERIFIABLE",
            reason="Protein or calorie values are unavailable to verify protein share.",
        )
    pct = (proteins * 4.0 / energy) * 100.0
    threshold = 20.0
    verdict = "TRUE" if pct >= threshold else "FALSE"
    reason = (
        f"{pct:.0f}% of total calories come from protein (≥{threshold:.0f}% required)."
        if verdict == "TRUE"
        else f"Only {pct:.0f}% of calories come from protein; High Protein needs ≥{threshold:.0f}%."
    )
    return ClaimResult(claim="High Protein", verdict=verdict, reason=reason)


def _check_low_sodium(n: dict[str, Any], _: str) -> ClaimResult:
    sodium_g = _get(n, "sodium_100g")
    salt = _get(n, "salt_100g")
    if sodium_g is not None:
        sodium_mg = sodium_g * 1000.0
    elif salt is not None:
        sodium_mg = salt * 400.0
    else:
        return ClaimResult(
            claim="Low Sodium",
            verdict="UNVERIFIABLE",
            reason="Salt/sodium data unavailable to verify claim.",
        )
    threshold_mg = 120.0
    verdict = "TRUE" if sodium_mg <= threshold_mg else "FALSE"
    reason = (
        f"Sodium is {sodium_mg:.0f}mg/100g (meets ≤{threshold_mg:.0f}mg/100g limit)."
        if verdict == "TRUE"
        else f"Sodium {sodium_mg:.0f}mg/100g exceeds ≤{threshold_mg:.0f}mg/100g Low Sodium limit."
    )
    return ClaimResult(claim="Low Sodium", verdict=verdict, reason=reason)


def _check_low_calorie(n: dict[str, Any], ingredients_text: str) -> ClaimResult:
    energy = _get(n, "energy-kcal_100g")
    substitutes = _find_sugar_replacements(ingredients_text)
    if energy is None:
        sub_note = f" Sweetened with {', '.join(substitutes)}." if substitutes else ""
        return ClaimResult(
            claim="Low Calorie / Diet",
            verdict="UNVERIFIABLE",
            reason=f"Energy (kcal) per 100g/ml is missing from the nutrition table.{sub_note}",
        )
    threshold = 40.0
    verdict = "TRUE" if energy <= threshold else "FALSE"
    reason = (
        f"Energy is {energy:.0f} kcal/100g (meets ≤{threshold:.0f} kcal/100g limit)."
        if verdict == "TRUE"
        else f"Energy is {energy:.0f} kcal/100g, exceeding ≤{threshold:.0f} kcal/100g limit."
    )
    return ClaimResult(claim="Low Calorie / Diet", verdict=verdict, reason=reason)


def _check_natural(_: dict[str, Any], ingredients_text: str) -> ClaimResult:
    if not ingredients_text or len(ingredients_text.strip()) < 3:
        return ClaimResult(
            claim="Natural / Pure",
            verdict="UNVERIFIABLE",
            reason="Ingredients unavailable to verify natural claim.",
        )
    additives = detect_additives(ingredients_text)
    synthetic = [a.ins for a in additives if a.concern in {"high", "medium", "low"}]
    has_art_flavor = bool(
        re.search(
            r"\bartificial\s+flavou?r|nature[-\s]?identical",
            ingredients_text,
            re.IGNORECASE,
        )
    )
    if synthetic or has_art_flavor:
        markers = synthetic[:3] + (["artificial flavour"] if has_art_flavor else [])
        reason = (
            "Lab-made or industrial ingredients found despite 'natural' claim: "
            f"{', '.join(markers)}."
        )
        return ClaimResult(
            claim="Natural / Pure",
            verdict="FALSE",
            reason=reason,
        )
    return ClaimResult(
        claim="Natural / Pure",
        verdict="TRUE",
        reason="No synthetic additives or artificial flavouring agents detected.",
    )


def _check_whole_grain(_: dict[str, Any], ingredients_text: str) -> ClaimResult:
    if not ingredients_text or len(ingredients_text.strip()) < 3:
        return ClaimResult(
            claim="Whole Grain / Multigrain",
            verdict="UNVERIFIABLE",
            reason="Ingredient list unavailable to verify grain content.",
        )
    tokens = [t.strip().lower() for t in ingredients_text.split(",") if t.strip()][:3]
    first_ing = tokens[0] if tokens else ""
    if "maida" in first_ing or "refined wheat" in first_ing:
        return ClaimResult(
            claim="Whole Grain / Multigrain",
            verdict="FALSE",
            reason="Main ingredient (#1 by weight) is refined flour (Maida), not whole grain.",
        )
    whole_grains = ("whole wheat", "wholemeal", "atta", "oats", "millet", "ragi")
    has_whole = any(w in " ".join(tokens) for w in whole_grains)
    return ClaimResult(
        claim="Whole Grain / Multigrain",
        verdict="TRUE" if has_whole else "FALSE",
        reason=(
            "Whole grain flour appears among the main ingredients."
            if has_whole
            else "No whole grain listed among top 3 ingredients."
        ),
    )
