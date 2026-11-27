"""
Front-of-pack marketing claim validator.
Detects claims made in product_name and OFF labels_tags, then verifies each claim
against nutriments and ingredients_text (FSSAI Labelling & Display 2020 + EU FIC 1169/2011).
"""
from __future__ import annotations

import contextlib
import re
from typing import Any

from app.ml.additive_detector import detect_additives
from app.ml.sugar_scanner import scan_sugars
from app.models.schemas import ClaimResult

_CLAIM_SIGNALS: list[tuple[str, re.Pattern[str], set[str]]] = [
    (
        "no_added_sugar",
        re.compile(r"\bno\s+added\s+sugar|unsweetened\b", re.IGNORECASE),
        {"en:no-added-sugar", "en:no-sugar-added"},
    ),
    (
        "sugar_free",
        re.compile(r"\bsugar[\s-]+free|zero\s+sugar\b", re.IGNORECASE),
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
        re.compile(r"\blow[\s-]+calorie|zero\s+cal", re.IGNORECASE),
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
    for key in validators:
        if key in detected_keys:
            res = validators[key](nutriments, ingredients_text)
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
            reason="Fat/100g nutrition data is missing.",
        )
    threshold = 3.0
    verdict = "TRUE" if fat <= threshold else "FALSE"
    reason = (
        f"Fat content is {fat:.1f}g/100g — meets ≤{threshold}g/100g low-fat rule."
        if verdict == "TRUE"
        else f"Fat content is {fat:.1f}g/100g, exceeding ≤{threshold}g/100g low-fat limit."
    )
    return ClaimResult(claim="Low Fat", verdict=verdict, reason=reason)


def _check_fat_free(n: dict[str, Any], _: str) -> ClaimResult:
    fat = _get(n, "fat_100g")
    if fat is None:
        return ClaimResult(
            claim="Fat Free",
            verdict="UNVERIFIABLE",
            reason="Fat/100g nutrition data is missing.",
        )
    threshold = 0.5
    verdict = "TRUE" if fat <= threshold else "FALSE"
    reason = (
        f"Fat content is {fat:.1f}g/100g — meets ≤{threshold}g/100g limit."
        if verdict == "TRUE"
        else f"Fat content is {fat:.1f}g/100g, exceeding ≤{threshold}g/100g Fat Free limit."
    )
    return ClaimResult(claim="Fat Free", verdict=verdict, reason=reason)


def _check_no_added_sugar(n: dict[str, Any], ingredients_text: str) -> ClaimResult:
    sugar_scan = scan_sugars(ingredients_text, n)
    sugars = sugar_scan.total_g
    if sugar_scan.aliases_found:
        listed = ", ".join(sugar_scan.aliases_found[:3])
        return ClaimResult(
            claim="No Added Sugar",
            verdict="FALSE",
            reason=f"Hidden sweetening agents found in ingredients: {listed}.",
        )
    if sugars is None:
        return ClaimResult(
            claim="No Added Sugar",
            verdict="UNVERIFIABLE",
            reason="Sugars/100g data not available to confirm claim.",
        )
    if sugars > 0.5 and re.search(r"\bsugar\b", ingredients_text, re.IGNORECASE):
        return ClaimResult(
            claim="No Added Sugar",
            verdict="FALSE",
            reason=f"Added sugar present with {sugars:.1f}g/100g total sugars.",
        )
    return ClaimResult(
        claim="No Added Sugar",
        verdict="TRUE" if sugars <= 5.0 else "UNVERIFIABLE",
        reason=f"Total sugars {sugars:.1f}g/100g with no listed sugar aliases.",
    )


def _check_sugar_free(n: dict[str, Any], _: str) -> ClaimResult:
    sugars = _get(n, "sugars_100g")
    if sugars is None:
        return ClaimResult(
            claim="Sugar Free",
            verdict="UNVERIFIABLE",
            reason="Sugars/100g nutrition data is missing.",
        )
    threshold = 0.5
    verdict = "TRUE" if sugars <= threshold else "FALSE"
    reason = (
        f"Sugars content is {sugars:.1f}g/100g — meets ≤{threshold}g/100g limit."
        if verdict == "TRUE"
        else f"Sugars content is {sugars:.1f}g/100g, exceeding ≤{threshold}g/100g Sugar Free limit."
    )
    return ClaimResult(claim="Sugar Free", verdict=verdict, reason=reason)


def _check_high_protein(n: dict[str, Any], _: str) -> ClaimResult:
    proteins = _get(n, "proteins_100g")
    energy = _get(n, "energy-kcal_100g")
    if proteins is None or energy is None or energy <= 0:
        return ClaimResult(
            claim="High Protein",
            verdict="UNVERIFIABLE",
            reason="Protein or calorie values unavailable to compute protein-energy share.",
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
    salt = _get(n, "salt_100g")
    if salt is None:
        return ClaimResult(
            claim="Low Sodium",
            verdict="UNVERIFIABLE",
            reason="Salt/sodium data unavailable.",
        )
    sodium_mg = salt * 400.0
    threshold_mg = 120.0
    verdict = "TRUE" if sodium_mg <= threshold_mg else "FALSE"
    reason = (
        f"Sodium is {sodium_mg:.0f}mg/100g (meets ≤{threshold_mg:.0f}mg/100g limit)."
        if verdict == "TRUE"
        else f"Sodium {sodium_mg:.0f}mg/100g exceeds ≤{threshold_mg:.0f}mg/100g Low Sodium limit."
    )
    return ClaimResult(claim="Low Sodium", verdict=verdict, reason=reason)


def _check_low_calorie(n: dict[str, Any], _: str) -> ClaimResult:
    energy = _get(n, "energy-kcal_100g")
    if energy is None:
        return ClaimResult(
            claim="Low Calorie",
            verdict="UNVERIFIABLE",
            reason="Energy kcal/100g data unavailable.",
        )
    threshold = 40.0
    verdict = "TRUE" if energy <= threshold else "FALSE"
    reason = (
        f"Energy is {energy:.0f} kcal/100g (meets ≤{threshold:.0f} kcal/100g limit)."
        if verdict == "TRUE"
        else f"Energy is {energy:.0f} kcal/100g, exceeding ≤{threshold:.0f} kcal/100g limit."
    )
    return ClaimResult(claim="Low Calorie", verdict=verdict, reason=reason)


def _check_natural(_: dict[str, Any], ingredients_text: str) -> ClaimResult:
    if not ingredients_text:
        return ClaimResult(
            claim="Natural / Pure",
            verdict="UNVERIFIABLE",
            reason="Ingredients unavailable.",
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
        reason = f"Synthetic ingredients detected despite claim: {', '.join(markers)}."
        return ClaimResult(
            claim="Natural / Pure",
            verdict="FALSE",
            reason=reason,
        )
    return ClaimResult(
        claim="Natural / Pure",
        verdict="TRUE",
        reason="No synthetic INS additives or artificial flavouring agents detected.",
    )


def _check_whole_grain(_: dict[str, Any], ingredients_text: str) -> ClaimResult:
    if not ingredients_text:
        return ClaimResult(
            claim="Whole Grain / Multigrain",
            verdict="UNVERIFIABLE",
            reason="Ingredient list unavailable.",
        )
    tokens = [t.strip().lower() for t in ingredients_text.split(",") if t.strip()][:3]
    first_ing = tokens[0] if tokens else ""
    if "maida" in first_ing or "refined wheat" in first_ing:
        return ClaimResult(
            claim="Whole Grain / Multigrain",
            verdict="FALSE",
            reason="Primary ingredient is refined flour (Maida), not whole grain.",
        )
    whole_grains = ("whole wheat", "wholemeal", "atta", "oats", "millet", "ragi")
    has_whole = any(w in " ".join(tokens) for w in whole_grains)
    return ClaimResult(
        claim="Whole Grain / Multigrain",
        verdict="TRUE" if has_whole else "FALSE",
        reason=(
            "Whole grain flour appears in the primary ingredient slots."
            if has_whole
            else "No whole grain listed among top 3 ingredients."
        ),
    )
