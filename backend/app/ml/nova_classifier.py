"""
NOVA classifier — deterministic industrial markers + 1.13M-sample LightGBM ensemble
using TF-IDF vocabulary (6,000), ingredients_db.csv features (15), and OFF nutriments (7).
"""
from __future__ import annotations

import logging
import warnings
from pathlib import Path
from typing import Any

from app.ml.additive_detector import detect_additives
from app.ml.ingredient_kb import (
    extract_nova_engineered_features,
    find_avoid_ingredients,
    split_top_ingredients,
)
from app.models.schemas import NOVAResult

logger = logging.getLogger(__name__)

NOVA4_TRIGGERS = {
    "flavour",
    "flavor",
    "artificial flavour",
    "artificial flavor",
    "natural flavour",
    "natural flavor",
    "nature identical",
    "nature-identical",
    "flavouring",
    "flavoring",
    "whey protein isolate",
    "soy protein isolate",
    "pea protein isolate",
    "protein isolate",
    "interesterified",
    "hydrogenated vegetable fat",
    "partially hydrogenated",
    "high fructose corn syrup",
    "hfcs",
    "corn syrup solids",
    "liquid glucose",
    "invert syrup",
    "maltodextrin",
}

NOVA4_ENUMBERS = {
    "E102", "E110", "E122", "E124", "E129", "E133", "E150", "E150D",
    "E211", "E220", "E249", "E250", "E252",
    "E319", "E320", "E321", "E322", "E338",
    "E407", "E412", "E415", "E450", "E451", "E466", "E471", "E472", "E476",
    "E621", "E627", "E631", "E635",
    "E950", "E951", "E952", "E954", "E955",
    "E1422", "E1442", "E1450",
}

NOVA2_ONLY = {
    "salt",
    "iodised salt",
    "sugar",
    "cane sugar",
    "honey",
    "oil",
    "olive oil",
    "mustard oil",
    "butter",
    "ghee",
    "vinegar",
    "water",
    "yeast",
    "spice",
    "spices",
    "herbs",
    "herb",
}

_NOVA_LABELS = {
    1: "Unprocessed",
    2: "Culinary ingredient",
    3: "Processed",
    4: "Ultra-processed",
}

_nova_bundle: Any = None


def classify_nova(
    ingredients_text: str,
    nutriments: dict[str, Any] | None = None,
) -> NOVAResult:
    """
    Classify NOVA 1-4:
    1. Deterministic industrial triggers (additives, flavours, isolates, HFCS) -> NOVA 4.
    2. 1.13M-trained nova_lgbm.joblib (TF-IDF + 22 KB/macro features) for general labels.
    """
    if not ingredients_text or len(ingredients_text.strip()) < 5:
        return NOVAResult(
            group=4,
            label="Ultra-processed",
            evidence=["Insufficient ingredient data"],
            confidence=0.5,
        )

    text_lower = ingredients_text.lower()
    evidence: list[str] = []

    for trigger in NOVA4_TRIGGERS:
        if trigger in text_lower:
            evidence.append(trigger)

    for additive in detect_additives(ingredients_text):
        if additive.ins in NOVA4_ENUMBERS:
            evidence.append(additive.ins)

    if evidence:
        return NOVAResult(
            group=4,
            label="Ultra-processed",
            evidence=list(dict.fromkeys(evidence)),
            confidence=1.0,
        )

    try:
        return _lgbm_classify(ingredients_text, nutriments or {})
    except Exception as exc:
        logger.warning("LightGBM NOVA classification failed: %s. Using heuristic.", exc)
        return _heuristic_fallback(text_lower)


def extract_features(ingredients_text: str, nutriments: dict[str, Any]) -> list[float]:
    """Return 14-element legacy feature vector aligned with the 7 OFF nutriment keys."""
    all_22 = extract_nova_engineered_features(ingredients_text, nutriments)
    # Map KB engineered metrics + trailing 7 OFF nutriments cleanly
    ing_count = all_22[0]
    ins_count = all_22[2]
    hidden_sugar = all_22[5]
    has_flavor = all_22[13]
    has_isolate = float("isolate" in ingredients_text.lower())
    density = ins_count / max(ing_count, 1.0)
    return [
        ing_count,
        ins_count,
        ins_count,
        hidden_sugar,
        has_flavor,
        has_isolate,
        density,
        *all_22[-7:],
    ]


def _lgbm_classify(ingredients_text: str, nutriments: dict[str, Any]) -> NOVAResult:
    bundle = _load_model()
    if bundle is None:
        return _heuristic_fallback(ingredients_text.lower())

    import numpy as np

    if isinstance(bundle, dict) and "vectorizer" in bundle and "model" in bundle:
        from scipy.sparse import csr_matrix, hstack

        x_tfidf = bundle["vectorizer"].transform([ingredients_text])
        eng_22 = extract_nova_engineered_features(ingredients_text, nutriments)
        x_full = hstack([x_tfidf, csr_matrix(np.array([eng_22], dtype=np.float32))])

        model = bundle["model"]
        proba = model.predict_proba(x_full)[0]
        raw_class = int(model.predict(x_full)[0])
        # Bundled 1.13M model uses 0-indexed classes [0, 1, 2, 3] -> NOVA 1..4
        is_zero_indexed = raw_class in {0, 1, 2, 3} and min(model.classes_) == 0
        group = max(1, min(4, raw_class + 1 if is_zero_indexed else raw_class))
        confidence = float(proba[group - 1]) if len(proba) >= group else float(max(proba))

        avoid_hits = find_avoid_ingredients(ingredients_text)
        ev_list = [a.ingredient for a in avoid_hits[:3]]
        if not ev_list:
            ev_list = [f"NOVA {group} ingredient & macro profile (LightGBM)"]
        return NOVAResult(
            group=group,
            label=_NOVA_LABELS.get(group, "Processed"),
            evidence=ev_list,
            confidence=round(confidence, 3),
        )

    # Standalone estimator fallback
    features = extract_features(ingredients_text, nutriments)
    x_vec = np.array([features])
    proba = bundle.predict_proba(x_vec)[0]
    group = int(bundle.predict(x_vec)[0])
    class_idx = max(0, min(len(proba) - 1, group - 1))
    return NOVAResult(
        group=group,
        label=_NOVA_LABELS.get(group, "Processed"),
        evidence=["NutriAudit NOVA LightGBM ensemble"],
        confidence=round(float(proba[class_idx]), 3),
    )


def _heuristic_fallback(text_lower: str) -> NOVAResult:
    raw_tokens, _ = split_top_ingredients(text_lower)
    tokens = {t.strip() for t in raw_tokens if t.strip()}
    if tokens and tokens.issubset(NOVA2_ONLY):
        return NOVAResult(
            group=2,
            label="Culinary ingredient",
            evidence=["All culinary ingredients"],
            confidence=0.85,
        )
    if len([t for t in tokens if len(t) > 2]) <= 3:
        return NOVAResult(
            group=1,
            label="Unprocessed",
            evidence=["Minimal whole ingredients"],
            confidence=0.75,
        )
    return NOVAResult(
        group=3,
        label="Processed",
        evidence=["Heuristic: multi-ingredient culinary processing"],
        confidence=0.65,
    )


def _load_model() -> Any:
    global _nova_bundle
    if _nova_bundle is not None:
        return _nova_bundle

    model_path = Path(__file__).parent / "models" / "nova_lgbm.joblib"
    if not model_path.exists():
        logger.info("nova_lgbm.joblib not found — using heuristic fallback.")
        return None

    try:
        import joblib

        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=UserWarning)
            _nova_bundle = joblib.load(model_path)
        logger.info("Loaded NOVA LightGBM model from %s", model_path)
        return _nova_bundle
    except Exception as exc:
        logger.warning("Failed to load NOVA LightGBM model: %s", exc)
        return None
