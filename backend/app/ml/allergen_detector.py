"""
Allergen detector for EU 14 + FSSAI Indian allergens.
Primary source: OFF allergens_tags.
Fallback/augmentation: regex pattern matching distinguishing definite ingredients
from shared-equipment / 'may contain' facility trace statements.
"""
from __future__ import annotations

import re

ALLERGEN_PATTERNS: dict[str, list[str]] = {
    "gluten": [
        r"\bwheat\b",
        r"\brye\b",
        r"\bbarley\b",
        r"\boats?\b",
        r"\bspelt\b",
        r"\bkamut\b",
        r"\bgluten\b",
        r"\batta\b",
        r"\bmaida\b",
        r"\bsuji\b",
        r"\bsemolina\b",
    ],
    "crustaceans": [
        r"\bshrimp\b",
        r"\bprawn\b",
        r"\bcrab\b",
        r"\blobster\b",
        r"\bcrayfish\b",
        r"\bcrustacean\b",
    ],
    "eggs": [r"\beggs?\b", r"\balbumin\b", r"\blysozyme\b", r"\bovomucin\b"],
    "fish": [
        r"\bfish\b",
        r"\bsalmon\b",
        r"\btuna\b",
        r"\banchov(?:y|ies)\b",
        r"\bcod\b",
        r"\btilapia\b",
        r"\bbasa\b",
    ],
    "peanuts": [r"\bpeanuts?\b", r"\bgroundnuts?\b", r"\barachis\b"],
    "soybeans": [r"\bsoya?\b", r"\bsoybeans?\b", r"\btofu\b", r"\btempeh\b", r"\bmiso\b"],
    "milk": [
        r"(?<!coconut\s)(?<!almond\s)(?<!oat\s)(?<!soy\s)(?<!soya\s)(?<!rice\s)(?<!cashew\s)\bmilk\b",
        r"\blactose\b",
        r"\bwhey\b",
        r"\bcasein\b",
        r"\bcaseinates?\b",
        r"(?<!ice\s)\bcream\b",
        r"(?<!cocoa\s)(?<!shea\s)(?<!peanut\s)(?<!almond\s)(?<!cashew\s)\bbutter\b",
        r"\bcheese\b",
        r"\bghee\b",
        r"\byogurt\b",
        r"\byoghurt\b",
        r"\bcurd\b",
        r"\bpaneer\b",
        r"\bkhoya\b",
        r"\bdahi\b",
    ],
    "nuts": [
        r"\balmonds?\b",
        r"\bcashews?\b",
        r"\bhazelnuts?\b",
        r"\bpecans?\b",
        r"\bpistachios?\b",
        r"\bwalnuts?\b",
        r"\bmacadamia\b",
        r"\bbrazil nuts?\b",
        r"\bchestnuts?\b",
        r"\bpine\s*nuts?\b",
        r"\btree\s*nuts?\b",
        r"(?<!betel\s)(?<!areca\s)(?<!shea\s)(?<!water\s)\bnuts?\b",
    ],
    "celery": [r"\bcelery\b", r"\bceleriac\b"],
    "mustard": [r"\bmustard\b", r"\braï\b"],
    "sesame": [r"\bsesame\b", r"\btahini\b", r"\bgingelly\b", r"\btil\b"],
    "sulphites": [
        r"\bsulphites?\b",
        r"\bsulfites?\b",
        r"\bsulphur dioxide\b",
        r"\bsulfur dioxide\b",
        r"\bmeta\s*bisulphites?\b",
        r"\bmeta\s*bisulfites?\b",
        r"\bbisulphites?\b",
        r"\bbisulfites?\b",
        r"\be\s*22[0-8]\b",
        r"\bins\s*22[0-8]\b",
    ],
    "lupin": [r"\blupine?\b", r"\blupin flour\b"],
    "molluscs": [r"\bmolluscs?\b", r"\bsquid\b", r"\boctopus\b", r"\bclams?\b", r"\boysters?\b"],
}

_COMPILED: dict[str, re.Pattern[str]] = {
    allergen: re.compile("|".join(patterns), re.IGNORECASE)
    for allergen, patterns in ALLERGEN_PATTERNS.items()
}

_SULPHITE_ADDITIVE_CODES = {
    "E220",
    "E221",
    "E222",
    "E223",
    "E224",
    "E225",
    "E226",
    "E227",
    "E228",
}

_TRACE_SPLIT_RE = re.compile(
    r"(?:"
    r"may\s+contain(?:\s+traces\s+of)?|"
    r"traces\s+of|"
    r"processed\s+(?:in|on)\s+(?:a\s+)?(?:facility|equipment|plant)\s+(?:that|which)\s+(?:also\s+)?processes?|"
    r"(?:manufactured|made|packed)\s+(?:in|on)\s+(?:a\s+)?(?:facility|equipment|line|plant)\s+(?:that|which)\s+(?:also\s+)?(?:processes?|handles?|uses?)"
    r")",
    re.IGNORECASE,
)

OFF_TAG_MAP: dict[str, str] = {
    "en:gluten": "gluten",
    "en:wheat": "gluten",
    "en:crustaceans": "crustaceans",
    "en:eggs": "eggs",
    "en:fish": "fish",
    "en:peanuts": "peanuts",
    "en:soybeans": "soybeans",
    "en:milk": "milk",
    "en:nuts": "nuts",
    "en:tree-nuts": "nuts",
    "en:celery": "celery",
    "en:mustard": "mustard",
    "en:sesame-seeds": "sesame",
    "en:sulphur-dioxide-and-sulphites": "sulphites",
    "en:lupin": "lupin",
    "en:molluscs": "molluscs",
}


def detect_allergen_details(
    ingredients_text: str,
    allergens_tags: list[str],
    additive_codes: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """
    Separate confirmed allergen ingredients from shared-equipment / 'may contain' trace warnings.
    Returns (confirmed_allergens, may_contain_allergens), both sorted.
    """
    confirmed: set[str] = set()
    may_contain: set[str] = set()

    for tag in allergens_tags:
        canonical = OFF_TAG_MAP.get(tag.lower())
        if canonical:
            confirmed.add(canonical)

    if additive_codes and any(code in _SULPHITE_ADDITIVE_CODES for code in additive_codes):
        confirmed.add("sulphites")

    if ingredients_text:
        split_match = _TRACE_SPLIT_RE.search(ingredients_text)
        main_text = ingredients_text[: split_match.start()] if split_match else ingredients_text
        trace_text = ingredients_text[split_match.start() :] if split_match else ""

        for allergen, pattern in _COMPILED.items():
            if pattern.search(main_text):
                confirmed.add(allergen)
            elif trace_text and pattern.search(trace_text):
                may_contain.add(allergen)

    # A definite allergen shouldn't also be duplicated in may_contain
    may_contain.difference_update(confirmed)
    return sorted(confirmed), sorted(may_contain)


def detect_allergens(
    ingredients_text: str,
    allergens_tags: list[str],
    additive_codes: list[str] | None = None,
) -> list[str]:
    """
    Backwards-compatible entry point returning sorted detected canonical allergens
    (includes both confirmed and trace mentions).
    """
    confirmed, may_contain = detect_allergen_details(
        ingredients_text, allergens_tags, additive_codes=additive_codes
    )
    return sorted(set(confirmed) | set(may_contain))
