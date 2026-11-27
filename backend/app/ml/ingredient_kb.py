"""
Ingredient knowledge base loader and shared feature extractor.
Backed by backend/data/ingredients_db.csv (8,752 ingredients) and aligned
with the 22 engineered features expected by the 1.13M-sample nova_lgbm.joblib.
"""
from __future__ import annotations

import contextlib
import csv
import logging
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
INGREDIENTS_CSV_PATH = BACKEND_DIR / "data" / "ingredients_db.csv"

NUTRITION_KEYS: tuple[str, ...] = (
    "energy-kcal_100g",
    "fat_100g",
    "saturated-fat_100g",
    "sugars_100g",
    "fiber_100g",
    "proteins_100g",
    "salt_100g",
)

_HIDDEN_SUGARS = (
    "sucrose",
    "fructose",
    "glucose",
    "dextrose",
    "maltose",
    "lactose",
    "maltodextrin",
    "hfcs",
    "high fructose corn syrup",
    "corn syrup",
    "liquid glucose",
    "invert",
    "jaggery",
    "agave",
)

_SWEETENERS = (
    "aspartame",
    "acesulfame",
    "sucralose",
    "saccharin",
    "cyclamate",
    "steviol",
    "e950",
    "e951",
    "e952",
    "e954",
    "e955",
    "950",
    "951",
    "955",
)

_INS_E_RE = re.compile(r"\b(?:e|ins\s*)\d{3,4}[a-z]?\b", re.IGNORECASE)
_CLEAN_TOKEN_RE = re.compile(r"\([^)]*\)|\[[^\]]*\]|\d+(?:\.\d+)?\s*%")


@dataclass(frozen=True)
class IngredientInfo:
    ingredient: str
    nova_group: int
    additive_risk: str
    artificial_flag: bool
    reason: str
    processing_penalty: float
    whole_food_bonus: float


@lru_cache(maxsize=1)
def get_ingredient_kb() -> dict[str, IngredientInfo]:
    """Load ingredients_db.csv into a case-insensitive lookup dictionary once per process."""
    if not INGREDIENTS_CSV_PATH.exists():
        logger.info("ingredients_db.csv not found at %s; KB lookups empty.", INGREDIENTS_CSV_PATH)
        return {}

    records: dict[str, IngredientInfo] = {}
    with open(INGREDIENTS_CSV_PATH, encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("ingredient") or "").strip()
            if not name:
                continue
            key = name.lower()
            records[key] = IngredientInfo(
                ingredient=name,
                nova_group=_to_int(row.get("nova_group"), default=3),
                additive_risk=(row.get("additive_risk") or "safe").strip().lower(),
                artificial_flag=(row.get("artificial_flag") or "").strip().upper() == "TRUE",
                reason=(row.get("reason") or "").strip(),
                processing_penalty=_to_float(row.get("processing_penalty"), default=0.0),
                whole_food_bonus=_to_float(row.get("whole_food_bonus"), default=0.0),
            )
    logger.info("Loaded %d entries from ingredients_db.csv", len(records))
    return records


def split_top_ingredients(ingredients_text: str) -> tuple[list[str], int]:
    """
    Split ingredient list on top-level commas/semicolons while preserving nested parentheses.
    Returns (tokens, max_parenthetical_depth).
    """
    if not ingredients_text:
        return [], 0

    cleaned = re.sub(r"^\s*ingredients?\s*[:\-–]\s*", "", ingredients_text.strip(), flags=re.I)
    items: list[str] = []
    current: list[str] = []
    depth = 0
    max_depth = 0

    for ch in cleaned:
        if ch in "([":
            depth += 1
            max_depth = max(max_depth, depth)
            current.append(ch)
        elif ch in ")]":
            depth = max(0, depth - 1)
            current.append(ch)
        elif ch in ",;" and depth == 0:
            token = "".join(current).strip(" .\t\r\n")
            if token:
                items.append(token)
            current = []
        else:
            current.append(ch)

    tail = "".join(current).strip(" .\t\r\n")
    if tail:
        items.append(tail)
    return items, max_depth


def extract_nova_engineered_features(
    ingredients_text: str,
    nutriments: dict[str, Any],
) -> list[float]:
    """
    Extract exact 22 engineered features expected by the 1.13M nova_lgbm.joblib bundle:
    15 ingredient/KB features + 7 nutrition features.
    """
    kb = get_ingredient_kb()
    tokens, max_depth = split_top_ingredients(ingredients_text)
    lower = ingredients_text.lower()

    penalties: list[float] = []
    bonuses: list[float] = []
    artificial_count = 0
    avoid_count = 0

    for token in tokens:
        clean_name = _CLEAN_TOKEN_RE.sub("", token).strip(" .:-").lower()
        info = kb.get(clean_name)
        if info is None:
            continue
        penalties.append(info.processing_penalty)
        bonuses.append(info.whole_food_bonus)
        if info.artificial_flag:
            artificial_count += 1
        if info.additive_risk == "avoid":
            avoid_count += 1

    ins_count = len(_INS_E_RE.findall(lower))
    hidden_sugar_count = sum(1 for s in _HIDDEN_SUGARS if s in lower)

    sugar_pos_score = 0.0
    for idx, token in enumerate(tokens, start=1):
        t_low = token.lower()
        if any(s in t_low for s in ("sugar", "sucrose", "fructose", "glucose", "syrup", "jaggery")):
            sugar_pos_score = 1.0 / idx
            break

    sweetener_count = sum(1 for sw in _SWEETENERS if sw in lower)
    has_palm_or_trans = float(
        any(p in lower for p in ("palm oil", "palmolein", "hydrogenated", "interesterified"))
    )
    has_art_flav = float(
        any(
            f in lower
            for f in (
                "artificial flavour",
                "artificial flavor",
                "nature-identical",
                "nature identical",
                "flavouring",
                "flavoring",
                "flavour",
                "flavor",
            )
        )
    )
    has_refined_flour = float(
        any(
            r in lower
            for r in ("maida", "refined wheat", "bleached flour", "enriched wheat flour")
        )
    )

    mean_penalty = sum(penalties) / len(penalties) if penalties else 0.0
    max_penalty = max(penalties) if penalties else 0.0
    mean_bonus = sum(bonuses) / len(bonuses) if bonuses else 0.0
    artificial_ratio = artificial_count / max(len(tokens), 1)

    nutr_vals = [_to_float(nutriments.get(key), default=0.0) for key in NUTRITION_KEYS]

    return [
        float(len(tokens)),
        float(max_depth),
        float(ins_count),
        float(avoid_count),
        float(avoid_count),
        float(hidden_sugar_count),
        float(sugar_pos_score),
        float(sweetener_count),
        float(mean_penalty),
        float(max_penalty),
        float(mean_bonus),
        float(artificial_ratio),
        has_palm_or_trans,
        has_art_flav,
        has_refined_flour,
        *nutr_vals,
    ]


def find_avoid_ingredients(ingredients_text: str) -> list[IngredientInfo]:
    """Return any top-level ingredients rated additive_risk=='avoid' in ingredients_db.csv."""
    kb = get_ingredient_kb()
    if not kb or not ingredients_text:
        return []
    tokens, _ = split_top_ingredients(ingredients_text)
    found: list[IngredientInfo] = []
    seen: set[str] = set()
    for token in tokens:
        clean_name = _CLEAN_TOKEN_RE.sub("", token).strip(" .:-").lower()
        info = kb.get(clean_name)
        if info and info.additive_risk == "avoid" and clean_name not in seen:
            seen.add(clean_name)
            found.append(info)
    return found


def _to_int(raw: str | None, *, default: int) -> int:
    if not raw:
        return default
    with contextlib.suppress(TypeError, ValueError):
        return int(float(raw.strip()))
    return default


def _to_float(raw: Any, *, default: float) -> float:
    if raw is None or raw == "":
        return default
    with contextlib.suppress(TypeError, ValueError):
        return float(raw)
    return default
