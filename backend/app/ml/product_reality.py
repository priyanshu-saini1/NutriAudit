"""
Reality summary engine:
- Beverage vs. Solid auto-detection (per 100ml vs per 100g, including liquid milks)
- Unified traffic-light macro severities (FSSAI HFSS / UK FSA thresholds)
- Sugar teaspoon conversion (1 tsp = 4g sugar)
- Top 3 ingredients by weight (stack-based bracket-aware splitting)
- Tri-state FSSAI dietary mark ('veg' | 'non_veg' | 'ambiguous')
- Category-aware context (infant formula, supplements, culinary fats)
- Plain-English summary & factor-by-factor verdict breakdown
"""
from __future__ import annotations

import contextlib
import html
import re
from typing import Any, Literal

from app.ml.additive_detector import ADDITIVES, scan_additives
from app.ml.category_clf import BEVERAGE_CLF_CLASSES, SOLID_CLF_CLASSES, predict_category
from app.ml.ingredient_kb import split_top_ingredients
from app.models.schemas import AdditiveEntry, RealitySummary, VerdictFactor

Severity = Literal["none", "medium", "high"]
Verdict = Literal["avoid", "limit", "clean"]
VegStatus = Literal["veg", "non_veg", "ambiguous"]
CategoryContext = Literal["general", "infant_formula", "supplement", "culinary_ingredient"]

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
    r"bars?|cereals?|muesli|granola|oats|jams?|sauces?|ketchups?|"
    r"spreads?|butters?|ghee|oils?|vinegars?|condiments?|syrups?|honey|"
    r"cheeses?|paneer|rusks?|breads?|flours?|"
    r"shrikhand|desserts?|sweets?|mithai|dry[\s-]+fruits?|raisins?|"
    r"seasonings?|entrees?|pizzas?|sandwiches?|soups?|"
    r"infant\s+formula|follow[-\s]?up\s+formula|"
    r"baking\s+soda|bicarbonates?\s+of\s+soda|beverage[\s-]+preparations?)\b",
    re.IGNORECASE,
)

# Solid cultured dairy is 100g unless explicitly labelled drinkable/liquid
_SOLID_DAIRY_EXCLUSION = re.compile(
    r"\b(?:yogurts?|yoghurts?|curds?|dahi)\b",
    re.IGNORECASE,
)
_DRINKABLE_DAIRY_RE = re.compile(
    r"\b(?:drink(?:ing|able)\s+yoghur?t|kefir)\b",
    re.IGNORECASE,
)

_PANTRY_DRY_EXCLUSIONS = re.compile(r"\b(?:masalas?|spices?|blended\s+spices|seeds?)\b", re.I)
_DRY_TEA_EXCLUSION = re.compile(r"\b(?:green|black|herbal|tulsi|assam|darjeeling)\s+teas?\b", re.I)

_UMBRELLA_TAGS = re.compile(
    r"\b(?:en:)?(?:plant-based-foods-and-beverages|plant-based foods and beverages|"
    r"foods-and-beverages|plant-based-foods|groceries|unknown|dairies)\b",
    re.IGNORECASE,
)

_FOOTNOTE_TAIL_RE = re.compile(
    r"(?:^|[.\n;,]|\s)\s*(?:"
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

_SECTION_LABEL_PREFIX_RE = re.compile(
    r"^(?:noodles?|masala|tastemaker|seasoning|sauce|filling|coating|biscuit|wafer)\s*[:\-–]\s*",
    re.IGNORECASE,
)

_BEVERAGE_TAGS = re.compile(
    r"\b(?:beverages?|fruit[-\s]juices?|fruit[-\s]drinks?|nectars?|sodas?|"
    r"carbonated[-\s]drinks?|soft[-\s]drinks?|energy[-\s]drinks?|iced[-\s]teas?|"
    r"lassi|buttermilk|chaas|coconut[-\s]water|sweetened[-\s]beverages?|drinks?|milkshakes?|"
    r"milks?|whole[-\s]milks?|pasteuri[sz]ed[-\s]milks?|uht[-\s]milks?|toned[-\s]milks?|"
    r"flavoured[-\s]milks?|flavored[-\s]milks?|dairy[-\s]drinks?|plant[-\s]milks?|"
    r"soy[-\s]milks?|almond[-\s]milks?|oat[-\s]milks?|kefirs?)\b",
    re.IGNORECASE,
)

_BEVERAGE_NAMES = re.compile(
    r"\b(?:juice|nectar|soda|cola|drink|beverage|frooti|maaza|slice|tropicana|"
    r"pepsi|coca[\s-]+cola|sprite|thums[\s-]+up|limca|mirinda|fanta|red[\s-]+bull|"
    r"lassi|chaas|buttermilk|milkshake|iced[\s-]+tea|lemonade|squash|sharbat|smoothie|"
    r"milky\s+milk|"
    r"(?:whole|toned|double\s+toned|skim(?:med)?|full\s+cream|pasteuri[sz]ed|uht|flavoured|flavored|badam|almond|soy|soya|oat|coconut)\s+milk)\b",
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
    r"\b(?:e422|e471|e472|e472[a-f]|e481|e631|e635|e904|"
    r"ins\s*422|ins\s*471|ins\s*472|ins\s*481|ins\s*631|ins\s*635|ins\s*904)\b|"
    r"(?:emulsifiers?|flavour\s+enhancers?|humectants?|glazing\s+agents?)"
    r"\s*[\[(][^)\]]*\b(?:422|471|472[a-f]?|481|631|635|904)\b[^)\]]*[\])]",
    re.IGNORECASE,
)

_INFANT_FORMULA_RE = re.compile(
    r"\b(?:infant\s*(?:formula|milk|cereal|food)|follow[-\s]?up\s+formula|"
    r"baby\s*(?:formula|food|milk|cereal)|lactogen|cerelac|similac|enfamil|nan\s+pro)\b",
    re.IGNORECASE,
)
_CULINARY_STAPLE_RE = re.compile(
    r"\b(?:butter|ghee|olive\s+oil|mustard\s+oil|sunflower\s+oil|coconut\s+oil|"
    r"groundnut\s+oil|cooking\s+oil|vegetable\s+oil|table\s+salt|iodised\s+salt|sea\s+salt)\b",
    re.IGNORECASE,
)
_SUPPLEMENT_RE = re.compile(
    r"\b(?:malt[-\s]?based\s+food|health\s+drink|nutrition(?:al)?\s+powder|"
    r"protein\s+powder|whey\s+protein|bournvita|horlicks|complan|protinex|ensure|"
    r"dietary[-\s]supplements?)\b",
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
    """Cut trailing packaging/batch/allergen footnote clauses after top-level breaks."""
    depth = 0
    for idx, ch in enumerate(text):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ".\n;,":
            match = _FOOTNOTE_TAIL_RE.match(text[idx:])
            if match is not None:
                return text[:idx].strip()

    # Also catch inline unpunctuated "ALLERGEN INFORMATION:" tail near end
    inline_allergen = re.search(
        r"\s+(?:allergen|allergy)\s*(?:advice|information|warning|note)\s*:",
        text,
        re.IGNORECASE,
    )
    if inline_allergen:
        return text[: inline_allergen.start()].strip()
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
    """Keep concise parentheticals like (19.5%); cleanly strip nested [(...)] or long sub-lists."""
    pairs = {"(": ")", "[": "]"}
    out: list[str] = []
    idx = 0
    n = len(token)

    while idx < n:
        ch = token[idx]
        if ch not in pairs:
            if ch in ")]":
                idx += 1
                continue
            out.append(ch)
            idx += 1
            continue

        stack: list[str] = [pairs[ch]]
        nested = False
        end = idx + 1
        while end < n and stack:
            c = token[end]
            if c in pairs:
                nested = True
                stack.append(pairs[c])
            elif c == stack[-1]:
                stack.pop()
            elif c in ")]" and len(stack) > 1 and c in stack:
                # Tolerate slightly mismatched closing brackets inside dirty OCR labels
                while stack and stack[-1] != c:
                    stack.pop()
                if stack:
                    stack.pop()
            end += 1

        closed_cleanly = len(stack) == 0
        inner = token[idx + 1 : end - 1] if closed_cleanly else token[idx + 1 : end]
        if closed_cleanly and not nested and len(inner) <= 35:
            out.append(token[idx:end])
        idx = end

    collapsed = re.sub(r"\s+", " ", "".join(out)).strip()
    collapsed = _SECTION_LABEL_PREFIX_RE.sub("", collapsed).strip()
    collapsed = re.sub(r"\s+\b(?:and|or|&)\s*$", "", collapsed, flags=re.IGNORECASE)
    return collapsed.strip(" .\"'*•+~-:\t\r\n")


def parse_top_ingredients(ingredients_text: str, limit: int = 3) -> list[str]:
    """Return top `limit` ingredients in weight order, clean of entities and footnotes."""
    sanitized = sanitize_label_text(ingredients_text)
    if not sanitized:
        return []

    without_prefix = re.sub(r"^\s*ingredients?\s*[:\-–]\s*", "", sanitized, flags=re.I)
    trimmed = _trim_footnote_tail(without_prefix)
    raw_tokens = _split_top_level_sentences(trimmed)
    if len(raw_tokens) == 1 and "," in raw_tokens[0] and len(raw_tokens[0]) > 60:
        unwrapped = _strip_verbose_parens(raw_tokens[0])
        if unwrapped and "," in unwrapped:
            raw_tokens = _split_top_level_sentences(_trim_footnote_tail(unwrapped))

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

    fallback, _ = split_top_ingredients(sanitized)
    return [t.strip(" .\"'*•+~-:\t\r\n") for t in fallback[:limit] if t.strip()]


def detect_is_beverage(
    product_name: str,
    category_tag: str | None,
    ingredients_text: str,
    nutriments: dict[str, Any],
) -> bool:
    """Return True when product is a ready-to-drink liquid beverage (including liquid milks)."""
    combined_meta = f"{product_name} {category_tag or ''}"
    if _DRINKABLE_DAIRY_RE.search(combined_meta):
        return True
    if _SOLID_EXCLUSIONS.search(combined_meta) or _SOLID_DAIRY_EXCLUSION.search(combined_meta):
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

    predicted_cat = predict_category(product_name, ingredients_text)
    if predicted_cat in BEVERAGE_CLF_CLASSES:
        return not ((kcal is not None and kcal > 160.0) or (fat is not None and fat > 8.0))
    if predicted_cat in SOLID_CLF_CLASSES:
        return False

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
    additives: list[AdditiveEntry] | None = None,
) -> tuple[VegStatus, str | None]:
    """Determine tri-state FSSAI Veg / Non-Veg / Ambiguous indicator."""
    all_tags = {t.lower() for t in (*labels_tags, *analysis_tags)}
    if "en:non-vegetarian" in all_tags or _NON_VEG_PATTERN.search(ingredients_text):
        return "non_veg", None

    detected = additives if additives is not None else scan_additives(ingredients_text).entries
    ambiguous_codes = [
        e.ins
        for e in detected
        if ADDITIVES.get(e.ins, {}).get("animal_ambiguous")
    ]
    has_ambiguous_regex = bool(_AMBIGUOUS_ANIMAL_ADDITIVES.search(ingredients_text))

    if (
        "en:vegetarian" not in all_tags
        and "en:vegan" not in all_tags
        and (ambiguous_codes or has_ambiguous_regex)
    ):
        codes_str = ", ".join(dict.fromkeys(ambiguous_codes)) if ambiguous_codes else "E471/E635"
        return (
            "ambiguous",
            f"Check green/brown dot on pack ({codes_str} can come from plant or animal sources).",
        )

    return "veg", None


def detect_category_context(
    product_name: str,
    category_tag: str | None,
    nova_group: int,
) -> tuple[CategoryContext, str | None]:
    """Identify categories that should not be judged like everyday adult snacks."""
    meta = f"{product_name} {category_tag or ''}"
    if _INFANT_FORMULA_RE.search(meta):
        return (
            "infant_formula",
            "Infant food / formula follows pediatric guidelines — adult HFSS snack limits "
            "do not apply to dry powder scoops.",
        )
    if _SUPPLEMENT_RE.search(meta):
        return (
            "supplement",
            "Drink mix / supplement powder values are per 100g dry powder; judge nutrition "
            "by an actual prepared scoop.",
        )
    if nova_group == 2 or _CULINARY_STAPLE_RE.search(meta):
        return (
            "culinary_ingredient",
            "Cooking fat / kitchen staple: per 100g looks concentrated because an actual "
            "serving is small (e.g. 5–15g).",
        )
    return "general", None


def compute_macro_severities(
    nutriments: dict[str, Any],
    is_beverage: bool,
) -> dict[str, Severity]:
    """
    Compute unified Green/Amber/Red thresholds matching Beverage (100ml) or Solid (100g) rules.
    Beverage thresholds are stricter (Sugars >11.25g/100ml = high/red).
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


def _build_verdict_breakdown(
    *,
    nova_group: int,
    high_concern_additives: int,
    medium_concern_additives: int,
    false_claims: int,
    nutriments: dict[str, Any],
    severities: dict[str, Severity],
    is_beverage: bool,
    unit_basis: str,
    sugar_tsp: float | None,
    sodium_is_estimated: bool,
    has_added_sugar_ingredients: bool,
) -> list[VerdictFactor]:
    factors: list[VerdictFactor] = []

    if nova_group == 4:
        factors.append(
            VerdictFactor(
                label="Processing level (NOVA 4)",
                observed="Ultra-processed",
                threshold="NOVA 1–2 preferred for daily staples",
                severity="medium",
                impact=(
                    "Contains industrial additives, flavourings, or processing aids beyond home "
                    "cooking."
                ),
                source="NOVA Food Classification (Monteiro et al.)",
            )
        )
    elif nova_group == 3:
        factors.append(
            VerdictFactor(
                label="Processing level (NOVA 3)",
                observed="Processed food",
                threshold="NOVA 1–2 least processed",
                severity="low",
                impact="Made with recognizable ingredients using basic culinary processing.",
                source="NOVA Food Classification (Monteiro et al.)",
            )
        )
    else:
        factors.append(
            VerdictFactor(
                label=f"Processing level (NOVA {nova_group})",
                observed="Minimal / Kitchen staple",
                threshold="NOVA 1–2 lowest processing",
                severity="positive",
                impact="Free of industrial cosmetic additives and ultra-processing markers.",
                source="NOVA Food Classification (Monteiro et al.)",
            )
        )

    if high_concern_additives > 0:
        factors.append(
            VerdictFactor(
                label="High-concern additives",
                observed=f"{high_concern_additives} flagged",
                threshold="0 recommended for daily foods",
                severity="high",
                impact="Includes synthetic dyes or preservatives flagged by EFSA/FSSAI studies.",
                source="EFSA / JECFA / FSSAI Additive Standards",
            )
        )
    elif medium_concern_additives > 0:
        factors.append(
            VerdictFactor(
                label="Moderate-concern additives",
                observed=f"{medium_concern_additives} flagged",
                threshold="Keep daily frequency low",
                severity="medium",
                impact=(
                    "Contains industrial emulsifiers, Class IV caramel, or synthetic "
                    "antioxidants."
                ),
                source="EFSA / JECFA / FSSAI Additive Standards",
            )
        )

    sugars = _safe_float(nutriments.get("sugars_100g"))
    if sugars is not None:
        red_lim = "11.25g" if is_beverage else "22.5g"
        med_lim = "2.5g" if is_beverage else "5.0g"
        tsp_txt = f" (~{sugar_tsp:.1f} tsp)" if sugar_tsp is not None else ""
        if severities["sugar_severity"] == "high":
            factors.append(
                VerdictFactor(
                    label="Total sugars",
                    observed=f"{sugars:.1f}g / {unit_basis}{tsp_txt}",
                    threshold=f"High > {red_lim} / {unit_basis}",
                    severity="high",
                    impact=(
                        "Exceeds the high-sugar cut-off and adds heavily to daily sugar intake."
                    ),
                    source="FSSAI HFSS / UK FSA Traffic-Light Model",
                )
            )
        elif severities["sugar_severity"] == "medium":
            lactose_note = (
                " Appears to be natural milk lactose with no added sugar listed."
                if not has_added_sugar_ingredients and is_beverage
                else ""
            )
            factors.append(
                VerdictFactor(
                    label="Total sugars",
                    observed=f"{sugars:.1f}g / {unit_basis}{tsp_txt}",
                    threshold=f"Moderate > {med_lim} / {unit_basis}",
                    severity="medium",
                    impact=f"Moderate sugar level for {unit_basis}.{lactose_note}",
                    source="FSSAI HFSS / UK FSA Traffic-Light Model",
                )
            )
        else:
            factors.append(
                VerdictFactor(
                    label="Total sugars",
                    observed=f"{sugars:.1f}g / {unit_basis}",
                    threshold=f"Low ≤ {med_lim} / {unit_basis}",
                    severity="positive",
                    impact="Low sugar content.",
                    source="FSSAI HFSS / UK FSA Traffic-Light Model",
                )
            )

    sat_fat = _safe_float(nutriments.get("saturated-fat_100g"))
    if sat_fat is not None and severities["sat_fat_severity"] != "none":
        red_lim = "2.5g" if is_beverage else "5.0g"
        med_lim = "0.75g" if is_beverage else "1.5g"
        sev = severities["sat_fat_severity"]
        thresh_prefix = f"High > {red_lim}" if sev == "high" else f"Moderate > {med_lim}"
        factors.append(
            VerdictFactor(
                label="Saturated fat",
                observed=f"{sat_fat:.1f}g / {unit_basis}",
                threshold=f"{thresh_prefix} / {unit_basis}",
                severity=sev,
                impact="Raises LDL cholesterol when eaten in large amounts daily.",
                source="ICMR-NIN / UK FSA Thresholds",
            )
        )

    fat = _safe_float(nutriments.get("fat_100g"))
    if fat is not None and severities["fat_severity"] == "high":
        red_lim = "8.75g" if is_beverage else "17.5g"
        factors.append(
            VerdictFactor(
                label="Total fat",
                observed=f"{fat:.1f}g / {unit_basis}",
                threshold=f"High > {red_lim} / {unit_basis}",
                severity="high",
                impact="Calorie-dense fat level per 100g/ml.",
                source="FSSAI HFSS / UK FSA Traffic-Light Model",
            )
        )

    salt = _safe_float(nutriments.get("salt_100g"))
    sodium_raw = _safe_float(nutriments.get("sodium_100g"))
    sodium_mg = (
        sodium_raw * 1000.0
        if sodium_raw is not None
        else (salt * 400.0 if salt is not None else None)
    )
    if sodium_mg is not None and severities["sodium_severity"] != "none":
        red_lim = "300mg" if is_beverage else "600mg"
        sev = severities["sodium_severity"]
        thresh_prefix = f"High > {red_lim}" if sev == "high" else "Moderate > 120mg"
        est_suffix = " (estimated from salt)" if sodium_is_estimated else ""
        factors.append(
            VerdictFactor(
                label="Sodium",
                observed=f"{sodium_mg:.0f}mg / {unit_basis}{est_suffix}",
                threshold=f"{thresh_prefix} / {unit_basis}",
                severity=sev,
                impact="Frequent high-sodium intake strains blood pressure over time.",
                source="WHO / FSSAI HFSS Sodium Limits",
            )
        )

    if false_claims > 0:
        factors.append(
            VerdictFactor(
                label="Front-of-pack claims",
                observed=f"{false_claims} contradicted",
                threshold="Claims must match nutrition & ingredients",
                severity="high",
                impact=(
                    "Marketing text on the pack conflicts with the nutrition label or ingredients."
                ),
                source="FSSAI Labelling & Display 2020 / EU FIC 1169/2011",
            )
        )

    return factors


def _build_plain_summary(
    *,
    verdict: Verdict,
    category_context: CategoryContext,
    top_ingredients: list[str],
    nova_group: int,
    high_concern_additives: int,
    additives_count: int,
    nutriments: dict[str, Any],
    severities: dict[str, Severity],
    unit_basis: str,
    sugar_tsp: float | None,
    has_ingredients: bool,
) -> tuple[str, str]:
    # 1. What it mostly is
    if top_ingredients:
        lowered = [item.lower() for item in top_ingredients[:3]]
        if len(lowered) == 1:
            what_part = f"Mostly {lowered[0]}."
        elif len(lowered) == 2:
            what_part = f"Mostly {lowered[0]} and {lowered[1]}."
        else:
            what_part = f"Mostly {lowered[0]}, {lowered[1]}, and {lowered[2]}."
    elif has_ingredients:
        what_part = "Packaged food product."
    else:
        what_part = (
            "Ingredient list is missing on this record, so full ingredient checks are incomplete."
        )

    # 2. Main concern or highlight
    concerns: list[str] = []
    sugars = _safe_float(nutriments.get("sugars_100g"))
    if severities["sugar_severity"] == "high" and sugars is not None:
        tsp_str = f", about {sugar_tsp:.1f} tsp" if sugar_tsp is not None else ""
        concerns.append(f"very high sugar ({sugars:.1f}g per {unit_basis}{tsp_str})")
    elif severities["sugar_severity"] == "medium" and sugars is not None:
        concerns.append(f"moderate sugar ({sugars:.1f}g per {unit_basis})")

    if severities["sat_fat_severity"] == "high":
        concerns.append("high saturated fat")
    if severities["sodium_severity"] == "high":
        concerns.append("high sodium")
    if high_concern_additives > 0:
        suffix = "s" if high_concern_additives > 1 else ""
        concerns.append(f"{high_concern_additives} high-concern additive{suffix}")
    elif additives_count >= 2:
        concerns.append(f"{additives_count} food additives")

    if concerns:
        joined = (
            concerns[0]
            if len(concerns) == 1
            else ", ".join(concerns[:-1]) + f", and {concerns[-1]}"
        )
        concern_part = f"Main watch-outs: {joined}."
    elif nova_group == 4:
        concern_part = (
            "Made with industrial processing ingredients rather than whole kitchen foods."
        )
    else:
        concern_part = (
            "No high-concern additives or excessive sugar, saturated fat, or salt detected."
        )

    # 3. Frequency guidance
    if category_context == "infant_formula":
        freq = (
            "Prepare and serve only as directed by your pediatrician — infant formulas should not "
            "be judged by adult snack cut-offs."
        )
    elif category_context == "culinary_ingredient":
        freq = (
            "Use in small cooking amounts (a teaspoon or thin spread) rather than large servings."
        )
    elif category_context == "supplement":
        freq = "Judge by a single prepared scoop/glass and check added sugars before daily use."
    elif verdict == "avoid":
        freq = "Best kept as an occasional treat rather than an everyday choice."
    elif verdict == "limit":
        freq = "Fine now and then in modest portions, not ideal as an unlimited daily staple."
    else:
        freq = "Good choice for regular, everyday eating."

    return f"{what_part} {concern_part} {freq}", freq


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
    additives: list[AdditiveEntry] | None = None,
    sodium_is_estimated: bool = False,
    has_added_sugar_ingredients: bool = True,
) -> RealitySummary:
    """Build complete RealitySummary object consumed by frontend summary and verdict breakdown."""
    is_beverage = detect_is_beverage(product_name, category_tag, ingredients_text, nutriments)
    unit_basis: Literal["100ml", "100g"] = "100ml" if is_beverage else "100g"
    severities = compute_macro_severities(nutriments, is_beverage)

    sugars = _safe_float(nutriments.get("sugars_100g"))
    sugar_tsp = round(sugars / 4.0, 1) if sugars is not None else None
    top_ingredients = parse_top_ingredients(ingredients_text, limit=3)

    detected_additives = (
        additives if additives is not None else scan_additives(ingredients_text).entries
    )
    veg_status, veg_note = detect_veg_status(
        ingredients_text, labels_tags, analysis_tags, additives=detected_additives
    )
    category_context, category_note = detect_category_context(
        product_name, category_tag, nova_group
    )

    verdict, label, summary_reason = _compute_verdict(
        nova_group=nova_group,
        high_concern_additives=high_concern_additives,
        false_claims=false_claims,
        severities=severities,
        is_beverage=is_beverage,
        category_context=category_context,
    )

    medium_additives = sum(1 for a in detected_additives if a.concern == "medium")
    verdict_breakdown = _build_verdict_breakdown(
        nova_group=nova_group,
        high_concern_additives=high_concern_additives,
        medium_concern_additives=medium_additives,
        false_claims=false_claims,
        nutriments=nutriments,
        severities=severities,
        is_beverage=is_beverage,
        unit_basis=unit_basis,
        sugar_tsp=sugar_tsp,
        sodium_is_estimated=sodium_is_estimated,
        has_added_sugar_ingredients=has_added_sugar_ingredients,
    )

    positive_notes: list[str] = []
    fiber = _safe_float(nutriments.get("fiber_100g"))
    protein = _safe_float(nutriments.get("proteins_100g"))
    if fiber is not None and fiber >= 6.0 and not is_beverage:
        positive_notes.append(f"High dietary fibre ({fiber:.1f}g/100g)")
    if protein is not None and (
        (is_beverage and protein >= 3.0) or (not is_beverage and protein >= 10.0)
    ):
        positive_notes.append(f"Good protein source ({protein:.1f}g/{unit_basis})")
    if (
        high_concern_additives == 0
        and len(detected_additives) == 0
        and len(ingredients_text.strip()) >= 3
    ):
        positive_notes.append("Zero declared INS/E-number additives")
    if is_beverage and sugars is not None and not has_added_sugar_ingredients and sugars <= 6.0:
        positive_notes.append("No added sugar (naturally occurring sugars only)")

    plain_summary, frequency_guidance = _build_plain_summary(
        verdict=verdict,
        category_context=category_context,
        top_ingredients=top_ingredients,
        nova_group=nova_group,
        high_concern_additives=high_concern_additives,
        additives_count=len(detected_additives),
        nutriments=nutriments,
        severities=severities,
        unit_basis=unit_basis,
        sugar_tsp=sugar_tsp,
        has_ingredients=len(ingredients_text.strip()) >= 3,
    )

    return RealitySummary(
        verdict=verdict,
        verdict_label=label,
        verdict_reason=summary_reason,
        plain_summary=plain_summary,
        frequency_guidance=frequency_guidance,
        verdict_breakdown=verdict_breakdown,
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
        category_context=category_context,
        category_note=category_note,
        positive_notes=positive_notes,
    )


def _compute_verdict(
    *,
    nova_group: int,
    high_concern_additives: int,
    false_claims: int,
    severities: dict[str, Severity],
    is_beverage: bool,
    category_context: CategoryContext = "general",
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

    hfss_risks = (
        severities["sugar_severity"],
        severities["sat_fat_severity"],
        severities["sodium_severity"],
    )
    has_red = severities["fat_severity"] == "high" or any(s == "high" for s in hfss_risks)
    has_amber = any(s == "medium" for s in hfss_risks)

    if category_context == "infant_formula" and high_concern_additives == 0 and false_claims == 0:
        return (
            "limit",
            "Infant Nutrition — Follow Pediatric Guidance",
            "Evaluated for infant feeding context (per 100g powder reflects lactose/fat density)",
        )

    if high_concern_additives > 0 or has_red or false_claims > 0:
        if (
            category_context == "culinary_ingredient"
            and high_concern_additives == 0
            and false_claims == 0
        ):
            return (
                "limit",
                "Culinary Staple — Use in Small Portions",
                " · ".join(reasons) or "Concentrated per 100g; use per teaspoon/pat",
            )
        return (
            "avoid",
            "High Concern — Limit & Keep Occasional",
            " · ".join(reasons) or "High risk profile",
        )

    if nova_group >= 3 or has_amber:
        if not reasons:
            if severities["sugar_severity"] == "medium":
                reasons.append("Moderate sugar")
            if severities["sat_fat_severity"] == "medium":
                reasons.append("Moderate saturated fat")
            if severities["sodium_severity"] == "medium":
                reasons.append("Moderate sodium")
        return (
            "limit",
            "Moderate Concern — Enjoy in Moderation",
            " · ".join(reasons) or "Moderate levels",
        )

    return (
        "clean",
        "Minimally Processed — Clean Everyday Choice",
        "Whole/minimal ingredients, low risk",
    )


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
