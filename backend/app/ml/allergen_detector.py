"""
Allergen detector for EU 14 + FSSAI Indian allergens.
Primary source: OFF allergens_tags.
Fallback/augmentation: regex pattern matching on ingredients_text with non-dairy plant-milk guards.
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
        # Exclude plant milks (coconut milk, oat milk, almond milk, soy milk, etc.)
        r"(?<!coconut\s)(?<!almond\s)(?<!oat\s)(?<!soy\s)(?<!soya\s)(?<!rice\s)(?<!cashew\s)\bmilk\b",
        r"\blactose\b",
        r"\bwhey\b",
        r"\bcasein\b",
        r"(?<!ice\s)\bcream\b",
        # Exclude cocoa butter, shea butter, peanut/almond/cashew butter
        r"(?<!cocoa\s)(?<!shea\s)(?<!peanut\s)(?<!almond\s)(?<!cashew\s)\bbutter\b",
        r"\bcheese\b",
        r"\bghee\b",
        r"\byogurt\b",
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
    ],
    "celery": [r"\bcelery\b", r"\bceleriac\b"],
    "mustard": [r"\bmustard\b", r"\braï\b"],
    "sesame": [r"\bsesame\b", r"\btahini\b", r"\bgingelly\b", r"\btil\b"],
    "sulphites": [
        r"\bsulphites?\b",
        r"\bsulfites?\b",
        r"\bsulphur dioxide\b",
        r"\bsulfur dioxide\b",
        r"\be220\b",
        r"\be221\b",
        r"\be222\b",
        r"\be223\b",
        r"\be224\b",
        r"\bins 220\b",
    ],
    "lupin": [r"\blupine?\b", r"\blupin flour\b"],
    "molluscs": [r"\bmolluscs?\b", r"\bsquid\b", r"\boctopus\b", r"\bclams?\b", r"\boysters?\b"],
}

_COMPILED: dict[str, re.Pattern[str]] = {
    allergen: re.compile("|".join(patterns), re.IGNORECASE)
    for allergen, patterns in ALLERGEN_PATTERNS.items()
}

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


def detect_allergens(ingredients_text: str, allergens_tags: list[str]) -> list[str]:
    """
    Detect major food allergens from OFF allergens_tags and ingredient text regex.
    Returns sorted canonical allergen identifiers.
    """
    detected: set[str] = set()

    for tag in allergens_tags:
        canonical = OFF_TAG_MAP.get(tag.lower())
        if canonical:
            detected.add(canonical)

    if ingredients_text:
        for allergen, pattern in _COMPILED.items():
            if pattern.search(ingredients_text):
                detected.add(allergen)

    return sorted(detected)
