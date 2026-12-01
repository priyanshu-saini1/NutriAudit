"""
NOVA classifier — deterministic industrial markers + 1.13M-sample LightGBM ensemble
using TF-IDF vocabulary (6,000), ingredients_db.csv features (15), and OFF nutriments (7).
"""
from __future__ import annotations

import logging
import re
import warnings
from pathlib import Path
from typing import Any

from app.ml.additive_detector import scan_additives
from app.ml.ingredient_kb import (
    extract_nova_engineered_features,
    find_avoid_ingredients,
    split_top_ingredients,
)
from app.ml.sugar_scanner import scan_sugars
from app.models.schemas import NOVAResult

logger = logging.getLogger(__name__)

# Canonical concept groups avoid duplicate chips like flavour + flavouring + artificial flavour
_NOVA4_TRIGGER_GROUPS: list[tuple[str, tuple[str, ...], bool]] = [
    (
        "Artificial flavouring",
        (
            "artificial flavour",
            "artificial flavor",
            "artificial flavouring",
            "artificial flavoring",
        ),
        False,
    ),
    ("Nature-identical flavouring", ("nature identical", "nature-identical"), False),
    (
        "Natural flavouring",
        ("natural flavour", "natural flavor", "natural flavouring", "natural flavoring"),
        False,
    ),
    # Generic flavour only added when none of the specific flavour categories matched
    ("Added flavouring", ("flavouring", "flavoring", "flavour", "flavor"), True),
    ("Whey protein isolate", ("whey protein isolate",), False),
    ("Soy protein isolate", ("soy protein isolate", "soya protein isolate"), False),
    ("Pea protein isolate", ("pea protein isolate",), False),
    (
        "Refined protein isolate",
        ("protein isolate", "hydrolyzed vegetable protein", "hydrolysed vegetable protein"),
        True,
    ),
    ("Interesterified vegetable fat", ("interesterified",), False),
    (
        "Hydrogenated vegetable fat",
        ("partially hydrogenated", "hydrogenated vegetable fat", "hydrogenated vegetable oil"),
        False,
    ),
    ("High-fructose corn syrup", ("high fructose corn syrup", "hfcs"), False),
    ("Corn syrup solids", ("corn syrup solids",), False),
    ("Liquid glucose", ("liquid glucose",), False),
    ("Invert sugar syrup", ("invert sugar syrup", "invert syrup"), False),
    ("Maltodextrin", ("maltodextrin",), False),
]

NOVA4_TRIGGERS = {
    phrase
    for _, phrases, _ in _NOVA4_TRIGGER_GROUPS
    for phrase in phrases
}

NOVA4_ENUMBERS = {
    "E102", "E104", "E110", "E120", "E122", "E124", "E127", "E129", "E133", "E150", "E150C",
    "E150D", "E171", "E210", "E211", "E212", "E220", "E221", "E222", "E223", "E224", "E249",
    "E250", "E251", "E252", "E319", "E320", "E321", "E322", "E338", "E339", "E340", "E341",
    "E385", "E407", "E412", "E415", "E420", "E422", "E433", "E435", "E450", "E451", "E452",
    "E466", "E471", "E472", "E472E", "E475", "E476", "E481", "E491", "E621", "E627", "E631",
    "E635", "E950", "E951", "E952", "E954", "E955", "E960", "E965", "E1400", "E1412", "E1420",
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


def _match_grouped_nova4_triggers(text_lower: str) -> list[str]:
    evidence: list[str] = []
    has_specific_flavor = False
    has_specific_isolate = False

    for canonical, phrases, fallback_only in _NOVA4_TRIGGER_GROUPS:
        matched = any(
            bool(re.search(rf"\b{re.escape(p)}\b", text_lower))
            if len(p) <= 7
            else (p in text_lower)
            for p in phrases
        )
        if not matched:
            continue

        is_flavor_group = "flavouring" in canonical.lower()
        is_isolate_group = "isolate" in canonical.lower() or "hydroly" in canonical.lower()

        if is_flavor_group:
            if fallback_only and has_specific_flavor:
                continue
            if not fallback_only:
                has_specific_flavor = True
        elif is_isolate_group:
            if fallback_only and has_specific_isolate:
                continue
            if not fallback_only:
                has_specific_isolate = True

        evidence.append(canonical)

    return list(dict.fromkeys(evidence))


def classify_nova(
    ingredients_text: str,
    nutriments: dict[str, Any] | None = None,
) -> NOVAResult:
    """
    Classify NOVA 1-4:
    1. Deterministic industrial triggers (additives, flavours, isolates, HFCS) -> NOVA 4.
    2. 1.13M-trained nova_lgbm.joblib (TF-IDF + 22 KB/macro features) for general labels.
    """
    if not ingredients_text or len(ingredients_text.strip()) < 3:
        return NOVAResult(
            group=4,
            label="Ultra-processed",
            evidence=["Insufficient ingredient data"],
            confidence=0.4,
        )

    text_lower = ingredients_text.lower()
    evidence = _match_grouped_nova4_triggers(text_lower)

    additive_scan = scan_additives(ingredients_text)
    for additive in additive_scan.entries:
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
        return _lgbm_classify(ingredients_text, nutriments or {}, additive_scan.entries)
    except Exception as exc:
        logger.warning("LightGBM NOVA classification failed: %s. Using heuristic.", exc)
        return _heuristic_fallback(text_lower)


def extract_features(ingredients_text: str, nutriments: dict[str, Any]) -> list[float]:
    """Return 14-element legacy feature vector aligned with the 7 OFF nutriment keys."""
    all_22 = extract_nova_engineered_features(ingredients_text, nutriments)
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


def _plain_ml_evidence(group: int, ing_count: int, avoid_hits: list[Any]) -> list[str]:
    if avoid_hits:
        return [f"Industrial ingredient detected: {a.ingredient}" for a in avoid_hits[:3]]
    if group == 1:
        return ["Minimal whole ingredients with no industrial processing additives"]
    if group == 2:
        return ["Basic kitchen cooking ingredient (such as oil, butter, salt, or sugar)"]
    if group == 3:
        return [
            "Processed or fermented food without industrial flavourings, dyes, or emulsifiers"
        ]
    return [
        f"Multi-ingredient commercial recipe ({ing_count} ingredients) matching processed pattern"
    ]


def _lgbm_classify(
    ingredients_text: str,
    nutriments: dict[str, Any],
    detected_additives: list[Any] | None = None,
) -> NOVAResult:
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
        is_zero_indexed = raw_class in {0, 1, 2, 3} and min(model.classes_) == 0
        group = max(1, min(4, raw_class + 1 if is_zero_indexed else raw_class))
        confidence = float(proba[group - 1]) if len(proba) >= group else float(max(proba))

        avoid_hits = find_avoid_ingredients(ingredients_text)
        ing_count = max(1, int(eng_22[0]))

        # Protect short whole/fermented foods (e.g. plain unsweetened yogurt + live cultures)
        # from false NOVA 4 predictions when zero industrial additives or hidden sugars exist.
        additives = detected_additives if detected_additives is not None else []
        non_benign_additives = [a for a in additives if a.concern != "none"]
        sugar_aliases = scan_sugars(ingredients_text, nutriments).aliases_found
        if (
            group == 4
            and not avoid_hits
            and not non_benign_additives
            and not sugar_aliases
            and ing_count <= 5
        ):
            group = 3
            confidence = min(confidence, 0.78)
            ev_list = [
                f"Short {ing_count}-ingredient recipe with no industrial additives or dyes"
            ]
        else:
            ev_list = _plain_ml_evidence(group, ing_count, avoid_hits)

        return NOVAResult(
            group=group,
            label=_NOVA_LABELS.get(group, "Processed"),
            evidence=ev_list,
            confidence=round(confidence, 3),
        )

    features = extract_features(ingredients_text, nutriments)
    x_vec = np.array([features])
    proba = bundle.predict_proba(x_vec)[0]
    group = int(bundle.predict(x_vec)[0])
    class_idx = max(0, min(len(proba) - 1, group - 1))
    return NOVAResult(
        group=group,
        label=_NOVA_LABELS.get(group, "Processed"),
        evidence=["Estimated from ingredient list and nutrition pattern"],
        confidence=round(float(proba[class_idx]), 3),
    )


def _heuristic_fallback(text_lower: str) -> NOVAResult:
    raw_tokens, _ = split_top_ingredients(text_lower)
    tokens = {t.strip() for t in raw_tokens if t.strip()}
    if tokens and tokens.issubset(NOVA2_ONLY):
        return NOVAResult(
            group=2,
            label="Culinary ingredient",
            evidence=["All basic kitchen cooking ingredients"],
            confidence=0.85,
        )
    if len([t for t in tokens if len(t) > 1]) <= 3:
        return NOVAResult(
            group=1,
            label="Unprocessed",
            evidence=["Minimal whole ingredients"],
            confidence=0.75,
        )
    return NOVAResult(
        group=3,
        label="Processed",
        evidence=["Simple multi-ingredient culinary mix without industrial markers"],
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
