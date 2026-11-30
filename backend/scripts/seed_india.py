#!/usr/bin/env python3
"""
seed_india.py — Idempotent batch-upserting CSV seed script.

Usage:
  python backend/scripts/seed_india.py --csv /path/to/india_products.csv
  INDIA_SEED_CSV_PATH=/path/to/file.csv python backend/scripts/seed_india.py
  python backend/scripts/seed_india.py   # uses backend/data/india_seed.csv

Schema (13 columns, case-insensitive, extra columns ignored):
  barcode, product_name, brands, ingredients_text, category_tag, image_url,
  energy_kcal_100g, fat_100g, saturated_fat_100g, sugars_100g,
  fiber_100g, proteins_100g, salt_100g

Modular: add column aliases to COLUMN_MAP to support future CC BY 4.0 CSV formats.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import datetime
import json
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

# Ensure app is importable whether run from repo root or backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.db.engine import engine  # noqa: E402
from app.ml.product_reality import sanitize_label_text  # noqa: E402
from app.models.product import Base  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("seed_india")

# Modular column alias map — extend aliases here for additional CSV sources
COLUMN_MAP: dict[str, list[str]] = {
    "barcode": ["barcode", "code", "ean", "upc", "product_code"],
    "product_name": ["product_name", "name", "product", "item_name", "food_name"],
    "brands": ["brands", "brand", "manufacturer", "company"],
    "ingredients_text": ["ingredients_text", "ingredients", "ingredient_list", "contents"],
    "category_tag": ["category_tag", "category", "categories", "food_category", "subcategory"],
    "image_url": ["image_url", "image", "photo_url", "image_front_url", "thumbnail"],
    "energy_kcal_100g": [
        "energy_kcal_100g",
        "energy_kcal",
        "calories_100g",
        "kcal_100g",
        "energy",
    ],
    "fat_100g": ["fat_100g", "fat", "total_fat_100g", "lipids_100g"],
    "saturated_fat_100g": ["saturated_fat_100g", "saturated_fat", "sat_fat_100g", "saturates_100g"],
    "sugars_100g": ["sugars_100g", "sugars", "total_sugars_100g", "sugar_100g"],
    "fiber_100g": ["fiber_100g", "fiber", "fibre_100g", "dietary_fiber_100g", "fibre"],
    "proteins_100g": ["proteins_100g", "proteins", "protein_100g", "protein"],
    "salt_100g": ["salt_100g", "salt", "sodium_100g", "nacl_100g"],
}

# OFF nutriments key mapping (CSV column -> OFF JSON key in nutriments column)
NUTRIMENTS_MAP: dict[str, str] = {
    "energy_kcal_100g": "energy-kcal_100g",
    "fat_100g": "fat_100g",
    "saturated_fat_100g": "saturated-fat_100g",
    "sugars_100g": "sugars_100g",
    "fiber_100g": "fiber_100g",
    "proteins_100g": "proteins_100g",
    "salt_100g": "salt_100g",
}

BATCH_SIZE = 500
MIN_INGREDIENTS_LEN = 10


@dataclass(frozen=True)
class SeedSummary:
    upserted: int = 0
    skipped: int = 0
    total: int = 0
    skipped_missing_file: bool = False


def resolve_csv_path(cli_path: str | None) -> Path:
    """Resolve seed CSV path: --csv flag -> INDIA_SEED_CSV_PATH env -> default."""
    raw = cli_path or os.getenv("INDIA_SEED_CSV_PATH") or get_settings().india_seed_csv_path
    candidate = Path(raw)
    if candidate.is_absolute() or candidate.exists():
        return candidate

    # Try resolving relative to repo root (`backend/data/india_seed.csv`) or `backend/`
    for base in (PROJECT_ROOT, BACKEND_DIR):
        anchored = base / raw
        if anchored.exists():
            return anchored
    return candidate


def build_header_map(headers: list[str]) -> dict[str, str]:
    """Map actual CSV headers (case-insensitive) to canonical field names via COLUMN_MAP."""
    normalized = {h.strip().lower().replace(" ", "_").replace("-", "_"): h for h in headers}
    mapping: dict[str, str] = {}
    for canonical, aliases in COLUMN_MAP.items():
        for alias in aliases:
            if alias in normalized:
                mapping[canonical] = normalized[alias]
                break
    return mapping


def parse_float(val: str | None) -> float | None:
    if not val or not val.strip():
        return None
    try:
        return float(val.strip())
    except ValueError:
        return None


def build_nutriments(row: dict[str, str | None], header_map: dict[str, str]) -> dict[str, float]:
    """Build OFF-keyed nutriments dict from CSV macro columns."""
    nutriments: dict[str, float] = {}
    for csv_col, off_key in NUTRIMENTS_MAP.items():
        actual_header = header_map.get(csv_col)
        if actual_header:
            val = parse_float(row.get(actual_header))
            if val is not None:
                nutriments[off_key] = val
    return nutriments


async def run_seed(
    csv_path: Path,
    target_engine: AsyncEngine | None = None,
) -> SeedSummary:
    """Stream and batch-upsert rows from CSV into product_cache idempotently."""
    if not csv_path.exists():
        logger.warning("Seed file not found at %s. Skipping seed; app starts cleanly.", csv_path)
        return SeedSummary(skipped_missing_file=True)

    active_engine = target_engine or engine
    logger.info("Seeding product_cache from: %s", csv_path)

    async with active_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    is_postgres = active_engine.dialect.name == "postgresql"
    total = 0
    skipped = 0
    upserted = 0

    with open(csv_path, encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            logger.error("CSV file has no headers. Aborting seed.")
            return SeedSummary()

        header_map = build_header_map(list(reader.fieldnames))
        missing = [
            req for req in ("barcode", "product_name", "ingredients_text") if req not in header_map
        ]
        if missing:
            logger.error(
                "CSV missing required columns %s. Found: %s", missing, list(reader.fieldnames)
            )
            return SeedSummary()

        batch: list[dict] = []

        async def flush_batch(rows_batch: list[dict]) -> int:
            if not rows_batch:
                return 0
            async with active_engine.begin() as conn:
                if is_postgres:
                    await _upsert_postgres_batch(conn, rows_batch)
                else:
                    await _upsert_sqlite_batch(conn, rows_batch)
            return len(rows_batch)

        now_ts = datetime.datetime.now(tz=datetime.UTC)
        now_iso = now_ts.isoformat()

        for row in reader:
            total += 1
            barcode = (row.get(header_map["barcode"]) or "").strip()
            product_name = sanitize_label_text(row.get(header_map["product_name"]))
            ingredients = sanitize_label_text(row.get(header_map["ingredients_text"]))

            if not barcode or not product_name or len(ingredients) < MIN_INGREDIENTS_LEN:
                skipped += 1
                continue

            raw_brands = sanitize_label_text(row.get(header_map.get("brands", "")))
            row_payload = {
                "barcode": barcode[:20],
                "product_name": product_name,
                "brands": raw_brands or None,
                "ingredients_text": ingredients,
                "category_tag": (row.get(header_map.get("category_tag", "")) or "").strip() or None,
                "image_url": (row.get(header_map.get("image_url", "")) or "").strip() or None,
                "nutriments": json.dumps(build_nutriments(row, header_map)),
                "source": "seed",
                "cached_at": now_ts if is_postgres else now_iso,
            }
            batch.append(row_payload)

            if len(batch) >= BATCH_SIZE:
                upserted += await flush_batch(batch)
                logger.info("Upserted %d rows...", upserted)
                batch.clear()

        if batch:
            upserted += await flush_batch(batch)

    logger.info("Seed complete: %d upserted, %d skipped, %d total.", upserted, skipped, total)
    return SeedSummary(upserted=upserted, skipped=skipped, total=total)


async def _upsert_postgres_batch(conn, batch: list[dict]) -> None:
    """Batch PostgreSQL upsert preserving newer live OFF rows unless ingredients changed."""
    stmt = text("""
        INSERT INTO product_cache
            (barcode, product_name, brands, ingredients_text,
             category_tag, image_url, nutriments, source, cached_at)
        VALUES
            (:barcode, :product_name, :brands, :ingredients_text,
             :category_tag, :image_url, CAST(:nutriments AS jsonb), :source, :cached_at)
        ON CONFLICT (barcode) DO UPDATE SET
            product_name     = EXCLUDED.product_name,
            brands           = EXCLUDED.brands,
            ingredients_text = EXCLUDED.ingredients_text,
            nutriments       = EXCLUDED.nutriments,
            category_tag     = EXCLUDED.category_tag,
            image_url        = EXCLUDED.image_url,
            cached_at        = EXCLUDED.cached_at,
            source           = EXCLUDED.source
        WHERE product_cache.source = 'seed'
    """)
    await conn.execute(stmt, batch)


async def _upsert_sqlite_batch(conn, batch: list[dict]) -> None:
    """Batch SQLite ON CONFLICT upsert preserving live OFF rows cleanly."""
    stmt = text("""
        INSERT INTO product_cache
            (barcode, product_name, brands, ingredients_text,
             category_tag, image_url, nutriments, nova_group,
             allergens_tags, labels_tags, source, cached_at)
        VALUES
            (:barcode, :product_name, :brands, :ingredients_text,
             :category_tag, :image_url, :nutriments, NULL,
             '[]', '[]', :source, :cached_at)
        ON CONFLICT (barcode) DO UPDATE SET
            product_name     = excluded.product_name,
            brands           = excluded.brands,
            ingredients_text = excluded.ingredients_text,
            nutriments       = excluded.nutriments,
            category_tag     = excluded.category_tag,
            image_url        = excluded.image_url,
            cached_at        = excluded.cached_at,
            source           = excluded.source
        WHERE product_cache.source = 'seed'
    """)
    await conn.execute(stmt, batch)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed NutriAudit product_cache from India CSV.")
    parser.add_argument("--csv", metavar="PATH", help="Path to the India products CSV file")
    args = parser.parse_args()
    asyncio.run(run_seed(resolve_csv_path(args.csv)))


if __name__ == "__main__":
    main()
