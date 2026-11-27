"""
Food category classifier backed by category_clf.joblib (LinearSVC + TF-IDF across 41 OFF classes).
Used to distinguish beverages (per 100ml) from solid foods (per 100g) when category tags are sparse.
"""
from __future__ import annotations

import logging
import warnings
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).resolve().parent / "models" / "category_clf.joblib"

BEVERAGE_CLF_CLASSES: frozenset[str] = frozenset(
    {
        "alcoholic beverages",
        "artificially sweetened beverages",
        "fruit juices",
        "fruit nectars",
        "plant-based milk substitutes",
        "sweetened beverages",
        "unsweetened beverages",
        "waters and flavored waters",
    }
)

SOLID_CLF_CLASSES: frozenset[str] = frozenset(
    {
        "appetizers",
        "biscuits and cakes",
        "bread",
        "breakfast cereals",
        "cereals",
        "cheese",
        "chocolate products",
        "dairy desserts",
        "dressings and sauces",
        "dried fruits",
        "eggs",
        "fats",
        "fish and seafood",
        "fruits",
        "ice cream",
        "legumes",
        "meat",
        "nuts",
        "offals",
        "one-dish meals",
        "pastries",
        "pizza pies and quiches",
        "potatoes",
        "processed meat",
        "salty and fatty products",
        "sandwiches",
        "sweets",
        "vegetables",
    }
)


@lru_cache(maxsize=1)
def _load_bundle() -> dict[str, Any] | None:
    if not MODEL_PATH.exists():
        logger.info("category_clf.joblib not found at %s; skipping ML fallback.", MODEL_PATH)
        return None
    try:
        import joblib

        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=UserWarning)
            bundle = joblib.load(MODEL_PATH)
        if isinstance(bundle, dict) and "vectorizer" in bundle and "model" in bundle:
            return bundle
        return None
    except Exception as exc:
        logger.warning("Failed to load category_clf.joblib: %s", exc)
        return None


def predict_category(product_name: str, ingredients_text: str) -> str | None:
    """Predict food category label (e.g. 'sweetened beverages', 'ice cream') from text."""
    bundle = _load_bundle()
    if bundle is None:
        return None
    combined = f"{product_name or ''} {ingredients_text or ''}".strip()
    if not combined:
        return None
    vec = bundle["vectorizer"].transform([combined])
    return str(bundle["model"].predict(vec)[0])
