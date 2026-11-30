"""
Write-through cache service.
Implements the 3-step barcode waterfall:
  1. Local product_cache
  2. in.openfoodfacts.org
  3. world.openfoodfacts.org (non-890 barcodes only)
"""
from __future__ import annotations

import contextlib
import datetime
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.product_reality import sanitize_label_text
from app.models.product import ProductCache
from app.models.schemas import ProductDetail
from app.services.off_client import OFFClient

logger = logging.getLogger(__name__)

PRODUCT_TTL_DAYS = 7

_NUTRIMENT_KEYS = (
    "energy-kcal_100g",
    "fat_100g",
    "saturated-fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "proteins_100g",
    "salt_100g",
    "sodium_100g",
)


def is_product_stale(cached_at: datetime.datetime) -> bool:
    """Return True if cached product exceeded the 7-day TTL."""
    now = datetime.datetime.now(tz=datetime.UTC)
    ts = cached_at if cached_at.tzinfo is not None else cached_at.replace(tzinfo=datetime.UTC)
    return (now - ts).days >= PRODUCT_TTL_DAYS


def parse_nova_group(raw: Any) -> int | None:
    """Safely coerce OFF nova_groups ('4', 4, '1,4', etc.) to int in 1..4."""
    if raw is None:
        return None
    if isinstance(raw, int) and 1 <= raw <= 4:
        return raw
    text = str(raw).strip()
    if not text:
        return None
    # Handle comma-separated values from OFF ('1,4' -> pick highest processing tier)
    digits = []
    for part in text.replace(";", ",").split(","):
        with contextlib.suppress(ValueError):
            val = int(float(part.strip()))
            if 1 <= val <= 4:
                digits.append(val)
    return max(digits) if digits else None


def normalize_nutriments(raw: dict[str, Any] | None) -> dict[str, float]:
    """Extract standard OFF-keyed macro floats into a clean immutable dict."""
    if not raw:
        return {}
    result: dict[str, float] = {}
    for key in _NUTRIMENT_KEYS:
        val = raw.get(key)
        if val is not None:
            with contextlib.suppress(TypeError, ValueError):
                result[key] = float(val)
    return result


async def get_or_fetch_product(
    barcode: str,
    session: AsyncSession,
) -> ProductCache | None:
    """
    Waterfall lookup:
    1. Local product_cache (returned immediately if fresh)
    2. in.openfoodfacts.org
    3. world.openfoodfacts.org (non-890 barcodes only)
    """
    result = await session.execute(select(ProductCache).where(ProductCache.barcode == barcode))
    cached = result.scalar_one_or_none()

    if cached is not None and not is_product_stale(cached.cached_at):
        return cached

    async with OFFClient() as client:
        product_data = await client.fetch_product_india(barcode)
        source = "off_in"

        if product_data is None and not barcode.startswith("890"):
            product_data = await client.fetch_product_world(barcode)
            source = "off_world"

    if product_data is None:
        return cached

    return await upsert_product(barcode, product_data, source, session)


def to_sanitized_product_detail(product: ProductCache) -> ProductDetail:
    """Return an immutable ProductDetail with decoded HTML entities and normalized spacing."""
    detail = ProductDetail.model_validate(product)
    clean_name = sanitize_label_text(product.product_name) or f"Product {product.barcode}"
    clean_brands = (sanitize_label_text(product.brands) or None) if product.brands else None
    return detail.model_copy(
        update={
            "product_name": clean_name,
            "brands": clean_brands,
            "ingredients_text": (
                sanitize_label_text(product.ingredients_text)
                if product.ingredients_text is not None
                else None
            ),
        }
    )


async def upsert_product(
    barcode: str,
    data: dict[str, Any],
    source: str,
    session: AsyncSession,
) -> ProductCache:
    """Insert or update a ProductCache row from OFF API data."""
    categories = data.get("categories_tags") or []
    category_tag = ", ".join(str(tag) for tag in categories[:6]) if categories else None
    merged_labels = list(
        dict.fromkeys(
            [*(data.get("labels_tags") or []), *(data.get("ingredients_analysis_tags") or [])]
        )
    )

    raw_name = data.get("product_name") or data.get("product_name_en") or f"Product {barcode}"
    raw_brands = data.get("brands")
    raw_ingredients = data.get("ingredients_text")

    values: dict[str, Any] = {
        "barcode": barcode,
        "product_name": sanitize_label_text(raw_name) or f"Product {barcode}",
        "brands": sanitize_label_text(raw_brands) or None if raw_brands else None,
        "ingredients_text": (
            sanitize_label_text(raw_ingredients) if raw_ingredients is not None else None
        ),
        "category_tag": category_tag,
        "image_url": data.get("image_url") or data.get("image_front_url"),
        "nutriments": normalize_nutriments(data.get("nutriments")),
        "nova_group": parse_nova_group(data.get("nova_groups") or data.get("nova_group")),
        "allergens_tags": list(data.get("allergens_tags") or []),
        "labels_tags": merged_labels,
        "source": source,
        "cached_at": datetime.datetime.now(tz=datetime.UTC),
    }

    existing = await session.get(ProductCache, barcode)
    if existing is not None:
        for key, value in values.items():
            setattr(existing, key, value)
        await session.commit()
        await session.refresh(existing)
        return existing

    new_product = ProductCache(**values)
    session.add(new_product)
    await session.commit()
    await session.refresh(new_product)
    return new_product
