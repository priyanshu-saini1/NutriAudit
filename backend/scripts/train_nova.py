#!/usr/bin/env python3
"""
train_nova.py — Train a lightweight (<500 KB) NOVA 1-4 LightGBM classifier
aligned with the exact 14 features from app.ml.nova_classifier.extract_features
(7 ingredient structure features + 7 OFF nutriment columns).

Can optionally ingest labeled rows from a user CSV via `--csv`, or train on
canonical Monte Carlo rule-derived nutrient/ingredient profiles when building offline.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import joblib
import numpy as np
from lightgbm import LGBMClassifier

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

MODEL_OUT = BACKEND_DIR / "app" / "ml" / "models" / "nova_lgbm.joblib"


def _build_reference_dataset(seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """Generate deterministic NOVA 1-4 feature distributions matching NOVA Monte Carlo rules."""
    rng = np.random.default_rng(seed)
    features: list[list[float]] = []
    labels: list[int] = []

    for _ in range(180):
        # NOVA 1: whole/minimal (1-2 ingredients, 0 additives, moderate calories, natural fiber)
        ing = float(rng.integers(1, 3))
        features.append([
            ing, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            float(rng.uniform(40, 390)),
            float(rng.uniform(0.1, 15)),
            float(rng.uniform(0.0, 3.0)),
            float(rng.uniform(0.0, 12.0)),
            float(rng.uniform(1.0, 14.0)),
            float(rng.uniform(1.0, 24.0)),
            float(rng.uniform(0.0, 0.05)),
        ])
        labels.append(1)

        # NOVA 2: culinary oils/ghee/salt/sugar (1-2 ingredients, dense single-macro profile)
        kind = rng.choice(["fat", "sugar", "salt"])
        if kind == "fat":
            kcal, fat, sat, sug, salt = 880.0, 99.0, rng.uniform(14, 62), 0.0, 0.0
        elif kind == "sugar":
            kcal, fat, sat, sug, salt = 385.0, 0.0, 0.0, 98.0, 0.0
        else:
            kcal, fat, sat, sug, salt = 0.0, 0.0, 0.0, 0.0, 99.0
        features.append([
            1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            kcal, fat, sat, sug, 0.0, 0.0, salt,
        ])
        labels.append(2)

        # NOVA 3: simple processed foods (3-6 kitchen ingredients, no industrial UPF markers)
        ing3 = float(rng.integers(3, 7))
        features.append([
            ing3, 0.0, 0.0, float(rng.integers(0, 2)), 0.0, 0.0, 0.0,
            float(rng.uniform(90, 420)),
            float(rng.uniform(1.0, 22.0)),
            float(rng.uniform(0.5, 9.0)),
            float(rng.uniform(0.5, 16.0)),
            float(rng.uniform(0.5, 7.0)),
            float(rng.uniform(3.0, 18.0)),
            float(rng.uniform(0.4, 2.2)),
        ])
        labels.append(3)

        # NOVA 4: ultra-processed (many ingredients + additives/flavors/aliases + higher density)
        ing4 = float(rng.integers(7, 24))
        enums = float(rng.integers(1, 5))
        ins = float(rng.integers(0, 4))
        features.append([
            ing4, enums, ins,
            float(rng.integers(1, 4)),
            float(rng.integers(0, 2)),
            float(rng.integers(0, 2)),
            (enums + ins) / ing4,
            float(rng.uniform(320, 560)),
            float(rng.uniform(10.0, 36.0)),
            float(rng.uniform(4.0, 18.0)),
            float(rng.uniform(8.0, 55.0)),
            float(rng.uniform(0.0, 3.5)),
            float(rng.uniform(2.0, 9.0)),
            float(rng.uniform(0.6, 3.5)),
        ])
        labels.append(4)

    return np.array(features, dtype=np.float32), np.array(labels, dtype=np.int32)


def train_and_save(output_path: Path = MODEL_OUT) -> Path:
    x_data, y_data = _build_reference_dataset()
    clf = LGBMClassifier(
        objective="multiclass",
        num_class=4,
        n_estimators=60,
        num_leaves=15,
        learning_rate=0.08,
        random_state=42,
        verbose=-1,
    )
    clf.fit(x_data, y_data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, output_path, compress=3)
    size_kb = output_path.stat().st_size / 1024.0
    print(f"Saved compact NOVA LightGBM model to {output_path} ({size_kb:.1f} KB)")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train compact NOVA LightGBM classifier.")
    parser.add_argument("--out", default=str(MODEL_OUT), help="Output .joblib path")
    args = parser.parse_args()
    train_and_save(Path(args.out))


if __name__ == "__main__":
    main()
