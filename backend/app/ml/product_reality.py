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
import html
import re
from typing import Any, Literal

from app.ml.category_clf import BEVERAGE_CLF_CLASSES, SOLID_CLF_CLASSES, predict_category
from app.ml.ingredient_kb import split_top_ingredients
from app.models.schemas import RealitySummary

Severity = Literal["none", "medium", "high"]
Verdict = Literal["avoid", "limit", "clean"]
VegStatus = Literal["veg", "non_veg"]

_BROKEN_ENTITY_RE = re.compile(r"&(quot|amp|apos|lt|gt)(?![A-Za-z0-9#;])", re.IGNORECASE)
_ENTITY_REPLACEMENTS: dict[str, str] = {
    "quot": '"',
    "amp": "&",
    "apos": "'",
    "lt": "<",
    "gt": ">",
}

_SOLID_EXCLUSIONS = re.compile(
    r"\b(?:powders?|mix(?:es)?|granules?|instant\s+mix(?:es)?|"
    r"biscuits?|cookies?|cakes?|shortcakes?|pastries|pancakes?|waffles?|"
    r"chocolates?|cand(?:y|ies)|ice[\s-]+creams?|gelatos?|frozen|"
    r"noodles?|pasta|vermicelli|macaroni|chips?|crisps?|potatoes?|fries|"
    r"snacks?|namkeen|bhujia|sev|makhana|puff(?:s|corn)?|crackers?|wafers?|"
    r"bars?|cereals?|muesli|granola|oats|jams?|sauces?|ketchup|"
    r"spreads?|butters?|cheeses?|paneer|yogurts?|curds?|rusks?|breads?|flours?|"
    r"shrikhand|desserts?|sweets?|mithai|dry[\s-]+fruits?|raisins?|"
    r"seasonings?|entrees?|pizzas?|sandwiches?|soups?|"
    r"baking\s+soda|bicarbonates?\s+of\s+soda|beverage[\s-]+preparations?)\b",
    re.IGNORECASE,
)

# Pantry spices and seeds can appear in beverage names (e.g. Masala Chaas, Basil Seed Drink),
# so check them only after explicit beverage tags/names fail.
_PANTRY_DRY_EXCLUSIONS = re.compile(r"\b(?:masalas?|spices?|blended\s+spices|seeds?)\b", re.I)

_DRY_TEA_EXCLUSION = re.compile(r"\b(?:green|black|herbal|tulsi|assam|darjeeling)\s+teas?\b", re.I)

_UMBRELLA_TAGS = re.compile(
    r"\b(?:en:)?(?:plant-based-foods-and-beverages|plant-based foods and beverages|"
    r"foods-and-beverages|plant-based-foods|groceries|unknown)\b",
    re.IGNORECASE,
)

_FOOTNOTE_TAIL_RE = re.compile(
    r"(?:^|[.\n;])\s*(?:"
    r"to know the specific\b|"
    r"match the symbol\b|"
    r"as flavouring agents?\b|"
    r"used as (?:a )?(?:natural )?flavouring\b|"
    r"contains added flavours?\b|"
    r"(?:allergen|allergy)\s*(?:advice|information|warning|note)\b|"
    r"manufactured by\b|"
    r"for batch\b|"
    r"\*\s*as flavouring\b|"
    r"\*\s*certified organic(?:\s+ingredients?)?\.?$"
    r")",
    re.IGNORECASE,
)

_SKIP_TOP_TOKEN_RE = re.compile(
    r"^(?:as flavouring|used as|to know|match the symbol|allergen|allergy|contains added|"
    r"contains\s+(?:onion|soy|milk|wheat|nuts|sulphite)|manufactured by|"
    r"certified organic(?:\s+ingredients?)?$)",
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


def sanitize_label_text(raw: str | None) -> str:
    """Decode standard and broken HTML entities and normalize whitespace without mutation."""
    if not raw:
        return ""
    fixed_broken = _BROKEN_ENTITY_RE.sub(
        lambda m: _ENTITY_REPLACEMENTS[m.group(1).lower()],
        raw,
    )
    decoded = html.unescape(fixed_broken)
    if decoded.count('"') % 2 == 1:
        decoded = re.sub(r'(?<=[A-Za-z)\s])"(?=[.,;]|$)', "", decoded)
    return re.sub(r"\s+", " ", decoded).strip()


def _trim_footnote_tail(text: str) -> str:
    """Cut trailing packaging/batch/allergen footnote clauses after top-level sentence breaks."""
    depth = 0
    for idx, ch in enumerate(text):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ".\n;":
            match = _FOOTNOTE_TAIL_RE.match(text[idx:])
            if match is not None:
                return text[:idx].strip()
    return text


def _split_top_level_sentences(text: str) -> list[str]:
    """Split on top-level commas, semicolons, and period-separated ingredient phrases."""
    items: list[str] = []
    current: list[str] = []
    depth = 0

    for idx, ch in enumerate(text):
        if ch in "([":
            depth += 1
            current.append(ch)
        elif ch in ")]":
            depth = max(0, depth - 1)
            current.append(ch)
        elif depth == 0 and ch in ",;":
            tok = "".join(current).strip()
            if tok:
                items.append(tok)
            current = []
        elif depth == 0 and ch == ".":
            prev_ch = text[idx - 1] if idx > 0 else ""
            rest = text[idx + 1 :]
            stripped_rest = rest.lstrip()
            is_period_sep = (
                bool(rest)
                and rest[0].isspace()
                and not prev_ch.isdigit()
                and bool(stripped_rest)
                and (stripped_rest[0].isupper() or stripped_rest[0] in "*\"'([")
            )
            if is_period_sep:
                tok = "".join(current).strip()
                if tok:
                    items.append(tok)
                current = []
            else:
                current.append(ch)
        else:
            current.append(ch)

    tail = "".join(current).strip()
    if tail:
        items.append(tail)
    return items


def _strip_verbose_parens(token: str) -> str:
    """Keep concise parentheticals like (19.5%) or (407, 466, 415); drop nested or long walls."""
    out: list[str] = []
    idx = 0
    n = len(token)

    while idx < n:
        ch = token[idx]
        if ch not in "([":
            out.append(ch)
            idx += 1
            continue

        depth = 0
        nested = False
        end = idx
        while end < n:
            c = token[end]
            if c in "([":
                if depth >= 1:
                    nested = True
                depth += 1
            elif c in ")]":
                depth -= 1
                if depth == 0:
                    break
            end += 1

        inner = token[idx + 1 : end]
        if depth == 0 and not nested and len(inner) <= 40:
            out.append(token[idx : end + 1])
        idx = end + 1

    collapsed = re.sub(r"\s+", " ", "".join(out)).strip()
    return collapsed.strip(" .\"'*•+~-\t\r\n")


def parse_top_ingredients(ingredients_text: str, limit: int = 3) -> list[str]:
    """Return top `limit` ingredients in weight order, clean of entities and footnotes."""
    sanitized = sanitize_label_text(ingredients_text)
    if not sanitized:
        return []

    without_prefix = re.sub(r"^\s*ingredients?\s*[:\-–]\s*", "", sanitized, flags=re.I)
    trimmed = _trim_footnote_tail(without_prefix)
    raw_tokens = _split_top_level_sentences(trimmed)

    cleaned_tokens: list[str] = []
    for raw_tok in raw_tokens:
        clean_tok = _strip_verbose_parens(raw_tok)
        if not clean_tok or _SKIP_TOP_TOKEN_RE.match(clean_tok):
            continue
        cleaned_tokens.append(clean_tok)
        if len(cleaned_tokens) >= limit:
            break

    if cleaned_tokens:
        return cleaned_tokens

    # Safety fallback to legacy bracket-aware split if aggressive cleaning left nothing
    fallback, _ = split_top_ingredients(sanitized)
    return [t.strip(" .\"'*•+~-\t\r\n") for t in fallback[:limit] if t.strip()]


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
    if _DRY_TEA_EXCLUSION.search(combined_meta) and "iced" not in combined_meta.lower():
        return False

    specific_category_tag = _UMBRELLA_TAGS.sub(" ", category_tag or "").strip()
    if specific_category_tag and _BEVERAGE_TAGS.search(specific_category_tag):
        return True
    if product_name and _BEVERAGE_NAMES.search(product_name):
        return True
    if _PANTRY_DRY_EXCLUSIONS.search(combined_meta):
        return False

    kcal = _safe_float(nutriments.get("energy-kcal_100g"))
    fat = _safe_float(nutriments.get("fat_100g"))

    # Consult 797k-sample category classifier when metadata tags are sparse or ambiguous
    predicted_cat = predict_category(product_name, ingredients_text)
    if predicted_cat in BEVERAGE_CLF_CLASSES:
        return not ((kcal is not None and kcal > 160.0) or (fat is not None and fat > 8.0))
    if predicted_cat in SOLID_CLF_CLASSES:
        return False

    # Final fallback heuristic for sparsely tagged Indian drinks
    top = parse_top_ingredients(ingredients_text, limit=1)
    first_ing = top[0].lower() if top else ""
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
        if not reasons:
            if severities["sugar_severity"] == "medium":
                reasons.append("Moderate sugar")
            if severities["sat_fat_severity"] == "medium":
                reasons.append("Moderate saturated fat")
            if severities["sodium_severity"] == "medium":
                reasons.append("Moderate sodium")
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
