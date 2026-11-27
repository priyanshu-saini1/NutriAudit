"""
Local product_cache search service + explicit live OFF fallback.
- PostgreSQL: ILIKE + pg_trgm similarity, Indian barcodes (890*) ranked first
- SQLite: LOWER() LIKE substring match (dev fallback)
- Live OFF fallback runs only on explicit submit (never on keystrokes) and uses SearchCache
"""
from __future__ import annotations

import datetime
import hashlib
import logging

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import ProductCache, SearchCache
from app.models.schemas import ProductStub
from app.services.cache import upsert_product
from app.services.off_client import OFFClient

logger = logging.getLogger(__name__)

PAGE_SIZE = 20
SEARCH_CACHE_TTL_SECONDS = 3600


def _session_is_postgres(session: AsyncSession) -> bool:
    """Detect dialect from the live SQLAlchemy session rather than static settings."""
    bind = session.get_bind()
    return bind.dialect.name == "postgresql"


def _query_hash(query: str, page: int) -> str:
    normalized = f"{query.strip().lower()}::p{page}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _is_search_cache_fresh(created_at: datetime.datetime) -> bool:
    now = datetime.datetime.now(tz=datetime.UTC)
    ts = created_at if created_at.tzinfo is not None else created_at.replace(tzinfo=datetime.UTC)
    return (now - ts).total_seconds() < SEARCH_CACHE_TTL_SECONDS


async def search_local(query: str, page: int, session: AsyncSession) -> list[ProductStub]:
    """
    Search product_cache with ingredients_text filter using dialect-appropriate matching.
    Indian barcodes (890*) are always ranked first.
    """
    offset = (page - 1) * PAGE_SIZE
    if _session_is_postgres(session):
        rows = await _search_postgres(query, offset, session)
    else:
        rows = await _search_sqlite(query, offset, session)
    return [ProductStub.model_validate(row) for row in rows]


async def _search_postgres(query: str, offset: int, session: AsyncSession) -> list[ProductCache]:
    like_q = f"%{query}%"
    stmt = (
        select(ProductCache)
        .where(
            ProductCache.ingredients_text.is_not(None),
            func.length(ProductCache.ingredients_text) > 10,
            or_(
                ProductCache.product_name.ilike(like_q),
                ProductCache.brands.ilike(like_q),
            ),
        )
        .order_by(
            case((ProductCache.barcode.like("890%"), 0), else_=1),
            func.similarity(ProductCache.product_name, query).desc(),
        )
        .limit(PAGE_SIZE)
        .offset(offset)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def _search_sqlite(query: str, offset: int, session: AsyncSession) -> list[ProductCache]:
    q_lower = f"%{query.lower()}%"
    stmt = (
        select(ProductCache)
        .where(
            ProductCache.ingredients_text.is_not(None),
            func.length(ProductCache.ingredients_text) > 10,
            or_(
                func.lower(ProductCache.product_name).like(q_lower),
                func.lower(ProductCache.brands).like(q_lower),
            ),
        )
        .order_by(
            case((ProductCache.barcode.like("890%"), 0), else_=1),
            ProductCache.product_name,
        )
        .limit(PAGE_SIZE)
        .offset(offset)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def search_live_fallback(
    query: str,
    page: int,
    existing: list[ProductStub],
    session: AsyncSession,
) -> list[ProductStub]:
    """
    Call in.openfoodfacts.org search (with 1h SearchCache), upsert hits into product_cache,
    and return merged list with local results + Indian 890* prioritization.
    """
    q_hash = _query_hash(query, page)
    cached_entry = await session.get(SearchCache, q_hash)

    existing_barcodes = {item.barcode for item in existing}
    if cached_entry is not None and _is_search_cache_fresh(cached_entry.created_at):
        merged = list(existing)
        for stub_dict in cached_entry.result_json:
            stub = ProductStub(**stub_dict)
            if stub.barcode not in existing_barcodes:
                merged.append(stub)
                existing_barcodes.add(stub.barcode)
        return _sort_indian_first(merged)

    try:
        async with OFFClient() as client:
            off_products = await client.search_india(query, page)
    except Exception as exc:
        logger.warning("OFF live search failed: %s. Returning local results only.", exc)
        return existing

    merged = list(existing)
    live_stubs: list[dict] = []

    for raw in off_products:
        barcode = str(raw.get("code") or "").strip()
        if not barcode or barcode in existing_barcodes:
            continue
        try:
            upserted = await upsert_product(barcode, raw, "off_in", session)
            stub = ProductStub.model_validate(upserted)
            merged.append(stub)
            live_stubs.append(stub.model_dump())
            existing_barcodes.add(barcode)
        except Exception as exc:
            logger.debug("Failed to upsert OFF search result %s: %s", barcode, exc)

    # Save search cache entry
    now = datetime.datetime.now(tz=datetime.UTC)
    if cached_entry is not None:
        cached_entry.result_json = live_stubs
        cached_entry.created_at = now
    else:
        session.add(
            SearchCache(
                query_hash=q_hash,
                query_text=query,
                page=page,
                result_json=live_stubs,
                created_at=now,
            )
        )
    await session.commit()

    return _sort_indian_first(merged)


def _sort_indian_first(items: list[ProductStub]) -> list[ProductStub]:
    return sorted(items, key=lambda p: (0 if p.barcode.startswith("890") else 1))
