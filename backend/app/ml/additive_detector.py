"""
INS/E-number additive detector tailored for Indian FSSAI & international labels.
Parses both explicit E/INS prefixes ('E471', 'INS 621') and FSSAI functional class
parenthetical groups ('Acidity Regulators (330, 331)', 'Emulsifier (471)').
"""
from __future__ import annotations

import re

from app.models.schemas import AdditiveEntry

_ENUMBER_RE = re.compile(r"\be(\d{3,4}[a-z]?)\b", re.IGNORECASE)
_INS_RE = re.compile(r"\bins\s*(\d{3,4}(?:\([ivx]+\)|[a-z])?)\b", re.IGNORECASE)

# Matches Indian label phrasing: 'Acidity Regulators (330, 331)', 'stabilizers (407, 466)'
_FUNCTIONAL_GROUP_RE = re.compile(
    r"\b(?:acidity\s+regulators?|emulsifiers?|stabilis(?:ers?|ing)(?:\s*agents?)?|"
    r"stabiliz(?:ers?|ing)(?:\s*agents?)?|preservatives?|thickeners?|thickening\s+agents?|"
    r"flavour\s+enhancers?|flavor\s+enhancers?|raising\s+agents?|antioxidants?|"
    r"humectants?|anti[-\s]?caking\s+agents?|sweeteners?|colours?|colors?|"
    r"firming\s+agents?|sequestrants?|gelling\s+agents?)"
    r"\s*\(([^)]{1,120})\)",
    re.IGNORECASE,
)
_INNER_CODE_RE = re.compile(r"\b(\d{3,4})(?:\([ivx]+\)|[a-z])?\b", re.IGNORECASE)

# Concern levels: none | low | medium | high
ADDITIVES: dict[str, dict[str, str]] = {
    # Colors
    "E100": {"name": "Curcumin", "function": "Color", "concern": "none"},
    "E101": {"name": "Riboflavin (B2)", "function": "Color", "concern": "none"},
    "E102": {
        "name": "Tartrazine",
        "function": "Color",
        "concern": "high",
        "note": "Linked to hyperactivity in children; restricted in several jurisdictions",
    },
    "E110": {
        "name": "Sunset Yellow FCF",
        "function": "Color",
        "concern": "high",
        "note": "Southampton 6 — hyperactivity concern in children",
    },
    "E120": {
        "name": "Cochineal (Carmine)",
        "function": "Color",
        "concern": "medium",
        "note": "Insect-derived dye; not vegetarian and may cause allergic reactions",
    },
    "E122": {
        "name": "Carmoisine",
        "function": "Color",
        "concern": "high",
        "note": "Southampton 6 synthetic azo dye",
    },
    "E124": {
        "name": "Ponceau 4R",
        "function": "Color",
        "concern": "high",
        "note": "Southampton 6 synthetic azo dye",
    },
    "E129": {
        "name": "Allura Red AC",
        "function": "Color",
        "concern": "high",
        "note": "Southampton 6 synthetic azo dye",
    },
    "E133": {
        "name": "Brilliant Blue FCF",
        "function": "Color",
        "concern": "medium",
        "note": "Synthetic triphenylmethane food dye",
    },
    "E150": {"name": "Caramel color", "function": "Color", "concern": "low"},
    "E150D": {
        "name": "Sulphite ammonia caramel",
        "function": "Color",
        "concern": "medium",
        "note": "Class IV caramel coloring linked to 4-MEI by-product concerns",
    },
    "E160": {"name": "Carotenoids", "function": "Color", "concern": "none"},
    # Preservatives
    "E200": {"name": "Sorbic acid", "function": "Preservative", "concern": "low"},
    "E202": {"name": "Potassium sorbate", "function": "Preservative", "concern": "low"},
    "E211": {
        "name": "Sodium benzoate",
        "function": "Preservative",
        "concern": "high",
        "note": "Can form benzene with ascorbic acid; hyperactivity concern",
    },
    "E220": {
        "name": "Sulphur dioxide",
        "function": "Preservative",
        "concern": "medium",
        "note": "Respiratory allergen for asthmatics (>10 ppm threshold)",
    },
    "E249": {
        "name": "Potassium nitrite",
        "function": "Preservative",
        "concern": "high",
        "note": "Processed meat curing agent; forms nitrosamines",
    },
    "E250": {
        "name": "Sodium nitrite",
        "function": "Preservative",
        "concern": "high",
        "note": "Processed meat curing agent; forms nitrosamines",
    },
    "E252": {"name": "Potassium nitrate", "function": "Preservative", "concern": "medium"},
    "E282": {"name": "Calcium propionate", "function": "Preservative", "concern": "low"},
    # Antioxidants & Acidity regulators
    "E300": {"name": "Ascorbic acid (Vitamin C)", "function": "Antioxidant", "concern": "none"},
    "E306": {"name": "Tocopherols (Vitamin E)", "function": "Antioxidant", "concern": "none"},
    "E319": {
        "name": "TBHQ",
        "function": "Antioxidant",
        "concern": "medium",
        "note": "Synthetic petroleum-derived antioxidant common in fried snacks",
    },
    "E320": {
        "name": "BHA",
        "function": "Antioxidant",
        "concern": "medium",
        "note": "Possible carcinogen at elevated chronic doses",
    },
    "E321": {"name": "BHT", "function": "Antioxidant", "concern": "medium"},
    "E322": {"name": "Lecithins", "function": "Emulsifier", "concern": "low"},
    "E330": {"name": "Citric acid", "function": "Acidity regulator", "concern": "none"},
    "E331": {"name": "Sodium citrates", "function": "Acidity regulator", "concern": "none"},
    "E338": {
        "name": "Phosphoric acid",
        "function": "Acidity regulator",
        "concern": "medium",
        "note": "Acidifier in colas associated with dental erosion & bone mineral concerns",
    },
    # Emulsifiers, Stabilizers & Raising agents
    "E407": {
        "name": "Carrageenan",
        "function": "Thickener/Emulsifier",
        "concern": "medium",
        "note": "Associated with gut mucosal inflammation concerns at high intakes",
    },
    "E412": {"name": "Guar gum", "function": "Thickener", "concern": "low"},
    "E415": {"name": "Xanthan gum", "function": "Thickener", "concern": "low"},
    "E440": {"name": "Pectin", "function": "Gelling agent", "concern": "none"},
    "E450": {"name": "Diphosphates", "function": "Raising agent", "concern": "low"},
    "E451": {"name": "Triphosphates", "function": "Stabilizer", "concern": "low"},
    "E466": {
        "name": "Carboxymethylcellulose (CMC)",
        "function": "Thickener",
        "concern": "medium",
        "note": "Gut microbiome disruption observed in controlled studies",
    },
    "E471": {
        "name": "Mono- and diglycerides of fatty acids",
        "function": "Emulsifier",
        "concern": "medium",
        "note": "NOVA 4 industrial marker; may derive from hydrogenated oils",
    },
    "E472": {
        "name": "Esters of mono- and diglycerides",
        "function": "Emulsifier",
        "concern": "medium",
    },
    "E476": {"name": "Polyglycerol polyricinoleate", "function": "Emulsifier", "concern": "low"},
    "E500": {"name": "Sodium carbonates", "function": "Raising agent", "concern": "none"},
    "E501": {"name": "Potassium carbonates", "function": "Raising agent", "concern": "none"},
    "E503": {"name": "Ammonium carbonates", "function": "Raising agent", "concern": "none"},
    "E508": {"name": "Potassium chloride", "function": "Salt substitute", "concern": "none"},
    "E551": {"name": "Silicon dioxide", "function": "Anti-caking agent", "concern": "low"},
    # Flavor enhancers
    "E621": {
        "name": "Monosodium glutamate (MSG)",
        "function": "Flavor enhancer",
        "concern": "low",
        "note": "Ultra-processed palatability enhancer",
    },
    "E627": {"name": "Disodium guanylate", "function": "Flavor enhancer", "concern": "low"},
    "E631": {"name": "Disodium inosinate", "function": "Flavor enhancer", "concern": "low"},
    "E635": {"name": "Disodium ribonucleotides", "function": "Flavor enhancer", "concern": "low"},
    # Sweeteners
    "E950": {"name": "Acesulfame K", "function": "Sweetener", "concern": "low"},
    "E951": {
        "name": "Aspartame",
        "function": "Sweetener",
        "concern": "medium",
        "note": "IARC Group 2B classification; mandatory PKU warning",
    },
    "E952": {"name": "Cyclamate", "function": "Sweetener", "concern": "medium"},
    "E954": {"name": "Saccharin", "function": "Sweetener", "concern": "low"},
    "E955": {"name": "Sucralose", "function": "Sweetener", "concern": "low"},
    "E960": {"name": "Steviol glycosides (Stevia)", "function": "Sweetener", "concern": "none"},
    # Modified starches (NOVA 4)
    "E1422": {
        "name": "Acetylated distarch adipate",
        "function": "Modified starch",
        "concern": "low",
    },
    "E1442": {
        "name": "Hydroxypropyl distarch phosphate",
        "function": "Modified starch",
        "concern": "low",
    },
    "E1450": {
        "name": "Starch sodium octenyl succinate",
        "function": "Modified starch",
        "concern": "low",
    },
}

INS_TO_E: dict[str, str] = {
    code.removeprefix("E"): code for code in ADDITIVES
}

_CONCERN_ORDER = {"high": 0, "medium": 1, "low": 2, "none": 3}


def _resolve_code(raw_code: str) -> str | None:
    """Resolve raw numeric/alphanumeric code (e.g. '150D', '471', '500(ii)') to ADDITIVES key."""
    cleaned = re.sub(r"\([ivx]+\)", "", raw_code, flags=re.IGNORECASE).upper().strip()
    if f"E{cleaned}" in ADDITIVES:
        return f"E{cleaned}"
    base_digits = re.sub(r"[A-Z]+$", "", cleaned)
    if base_digits in INS_TO_E:
        return INS_TO_E[base_digits]
    return None


def detect_additives(ingredients_text: str) -> list[AdditiveEntry]:
    """
    Detect E-numbers and INS codes in ingredient text (including FSSAI bracketed groups).
    Returns deduplicated entries sorted by concern severity (high -> none).
    """
    if not ingredients_text:
        return []

    found_keys: set[str] = set()

    for match in _ENUMBER_RE.finditer(ingredients_text):
        resolved = _resolve_code(match.group(1))
        if resolved:
            found_keys.add(resolved)

    for match in _INS_RE.finditer(ingredients_text):
        resolved = _resolve_code(match.group(1))
        if resolved:
            found_keys.add(resolved)

    for group_match in _FUNCTIONAL_GROUP_RE.finditer(ingredients_text):
        for code_match in _INNER_CODE_RE.finditer(group_match.group(1)):
            resolved = _resolve_code(code_match.group(1))
            if resolved:
                found_keys.add(resolved)

    entries = [
        AdditiveEntry(
            ins=key,
            name=ADDITIVES[key]["name"],
            function=ADDITIVES[key]["function"],
            concern=ADDITIVES[key]["concern"],
            note=ADDITIVES[key].get("note"),
        )
        for key in found_keys
    ]
    entries.sort(key=lambda e: (_CONCERN_ORDER.get(e.concern, 99), e.ins))
    return entries
