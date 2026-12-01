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
import re
from typing import Any, Literal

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

_SERVING_NUTRIMENT_KEYS = (
    "energy-kcal_serving",
    "fat_serving",
    "saturated-fat_serving",
    "carbohydrates_serving",
    "sugars_serving",
    "fiber_serving",
    "proteins_serving",
    "salt_serving",
    "sodium_serving",
)

_MULTIPACK_QTY_RE = re.compile(
    r"\b(\d+)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(kg|gms?|grams?|g|ml|litres?|liters?|l)\b",
    re.IGNORECASE,
)
_UNIT_QTY_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(kg|gms?|grams?|g|ml|litres?|liters?|l)\b",
    re.IGNORECASE,
)
_PAREN_UNIT_QTY_RE = re.compile(
    r"\(\s*(\d+(?:\.\d+)?)\s*(kg|gms?|grams?|g|ml|litres?|liters?|l)\b\s*\)",
    re.IGNORECASE,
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


def _extract_nutriment_subset(
    raw: dict[str, Any] | None,
    keys: tuple[str, ...],
) -> dict[str, float]:
    """Extract numeric nutriment keys into a clean immutable dict."""
    if not raw:
        return {}
    result: dict[str, float] = {}
    for key in keys:
        val = raw.get(key)
        if val is not None:
            with contextlib.suppress(TypeError, ValueError):
                parsed = float(val)
                if parsed >= 0:
                    result[key] = parsed
    return result


def normalize_nutriments(raw: dict[str, Any] | None) -> dict[str, float]:
    """Extract standard OFF-keyed 100g/100ml macro floats into a clean immutable dict."""
    return _extract_nutriment_subset(raw, _NUTRIMENT_KEYS)


def normalize_serving_nutriments(raw: dict[str, Any] | None) -> dict[str, float]:
    """Extract standard OFF-keyed per-serving macro floats into a clean immutable dict."""
    return _extract_nutriment_subset(raw, _SERVING_NUTRIMENT_KEYS)


def _scale_unit_to_base(value: float, unit_raw: str) -> tuple[float, Literal["g", "ml"]]:
    unit = unit_raw.lower()
    if unit == "kg":
        return round(value * 1000.0, 2), "g"
    if unit in {"l", "liter", "liters", "litre", "litres"}:
        return round(value * 1000.0, 2), "ml"
    if unit == "ml":
        return round(value, 2), "ml"
    return round(value, 2), "g"


def parse_quantity_amount(text: str | None) -> tuple[float | None, Literal["g", "ml"] | None]:
    """Parse unambiguous quantity text like '30 g', '200 ml', '2 x 75g', or '1 biscuit (12.5g)'.

    Returns (None, None) when no explicit g/kg/ml/l weight or volume is given (never guesses).
    """
    if not text:
        return None, None
    cleaned = str(text).strip()
    if not cleaned:
        return None, None

    # Prefer multipack multiplication ('4 x 75 g'), then outer total weight ('200 g (50 g x 4)')
    outside = re.sub(r"\([^)]*\)", " ", cleaned)
    outer_multi = _MULTIPACK_QTY_RE.search(outside)
    if outer_multi:
        total = int(outer_multi.group(1)) * float(outer_multi.group(2))
        return _scale_unit_to_base(total, outer_multi.group(3))

    outer_single = _UNIT_QTY_RE.search(outside)
    if outer_single:
        return _scale_unit_to_base(float(outer_single.group(1)), outer_single.group(2))

    paren_match = _PAREN_UNIT_QTY_RE.search(cleaned)
    if paren_match:
        return _scale_unit_to_base(float(paren_match.group(1)), paren_match.group(2))

    full_multi = _MULTIPACK_QTY_RE.search(cleaned)
    if full_multi:
        total = int(full_multi.group(1)) * float(full_multi.group(2))
        return _scale_unit_to_base(total, full_multi.group(3))

    full_single = _UNIT_QTY_RE.search(cleaned)
    if full_single:
        return _scale_unit_to_base(float(full_single.group(1)), full_single.group(2))

    return None, None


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
    raw_analysis_tags = [str(tag) for tag in (data.get("ingredients_analysis_tags") or [])]
    merged_labels = list(
        dict.fromkeys([*(data.get("labels_tags") or []), *raw_analysis_tags])
    )

    raw_name = data.get("product_name") or data.get("product_name_en") or f"Product {barcode}"
    raw_brands = data.get("brands")
    raw_ingredients = data.get("ingredients_text")
    raw_nutriments = data.get("nutriments")

    raw_serving_size = str(data.get("serving_size")).strip() if data.get("serving_size") else None
    serving_qty: float | None = None
    if data.get("serving_quantity") is not None:
        with contextlib.suppress(TypeError, ValueError):
            parsed_sq = float(data["serving_quantity"])
            if parsed_sq > 0:
                serving_qty = round(parsed_sq, 2)
    if serving_qty is None:
        serving_qty, _ = parse_quantity_amount(raw_serving_size)

    raw_package_qty = str(data.get("quantity")).strip() if data.get("quantity") else None
    package_qty_g, _ = parse_quantity_amount(raw_package_qty)

    values: dict[str, Any] = {
        "barcode": barcode,
        "product_name": sanitize_label_text(raw_name) or f"Product {barcode}",
        "brands": sanitize_label_text(raw_brands) or None if raw_brands else None,
        "ingredients_text": (
            sanitize_label_text(raw_ingredients) if raw_ingredients is not None else None
        ),
        "category_tag": category_tag,
        "image_url": data.get("image_url") or data.get("image_front_url"),
        "nutriments": normalize_nutriments(raw_nutriments),
        "nova_group": parse_nova_group(data.get("nova_groups") or data.get("nova_group")),
        "allergens_tags": list(data.get("allergens_tags") or []),
        "labels_tags": merged_labels,
        "analysis_tags": raw_analysis_tags,
        "serving_size": sanitize_label_text(raw_serving_size) if raw_serving_size else None,
        "serving_quantity": serving_qty,
        "package_quantity": (
            sanitize_label_text(raw_package_qty) if raw_package_qty else None
        ),
        "package_quantity_g": package_qty_g,
        "serving_nutriments": normalize_serving_nutriments(raw_nutriments),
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
