"""
Open Food Facts async HTTP client.
- India-first URL routing (in.openfoodfacts.org -> world.openfoodfacts.org)
- Strict rate limiting: 15 req/min product read
- Retry with exponential backoff on transient transport errors (tenacity)
"""
from __future__ import annotations

import asyncio
import logging
from types import TracebackType
from typing import Any
from weakref import WeakKeyDictionary

import httpx
from aiolimiter import AsyncLimiter
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Per-event-loop token bucket prevents cross-loop RuntimeWarnings in tests/reloads
_loop_limiters: WeakKeyDictionary[asyncio.AbstractEventLoop, AsyncLimiter] = (
    WeakKeyDictionary()
)


def _get_product_limiter() -> AsyncLimiter:
    loop = asyncio.get_running_loop()
    limiter = _loop_limiters.get(loop)
    if limiter is None:
        limiter = AsyncLimiter(max_rate=settings.off_product_rpm, time_period=60)
        _loop_limiters[loop] = limiter
    return limiter


OFF_PRODUCT_FIELDS = (
    "product_name,product_name_en,brands,ingredients_text,nutriments,"
    "nova_groups,nova_group,allergens_tags,labels_tags,ingredients_analysis_tags,"
    "serving_size,serving_quantity,image_url,image_front_url,categories_tags,"
    "countries_tags,quantity"
)


class OFFClient:
    """Context-manager async client for Open Food Facts API."""

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> OFFClient:
        self._client = httpx.AsyncClient(
            headers={"User-Agent": settings.off_user_agent},
            timeout=httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=2.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
            follow_redirects=False,
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._client:
            await self._client.aclose()

    @retry(
        retry=retry_if_exception_type(httpx.TransportError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=True,
    )
    async def _get(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        assert self._client, "Use OFFClient as an async context manager"
        try:
            resp = await self._client.get(url, params=params)
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as exc:
            logger.warning("OFF API HTTP error on %s: %s", url, exc)
            return None

    async def fetch_product_india(self, barcode: str) -> dict[str, Any] | None:
        """Fetch a single product from in.openfoodfacts.org."""
        product_limiter = _get_product_limiter()
        async with product_limiter:
            url = f"{settings.off_india_base_url}/api/v2/product/{barcode}"
            data = await self._get(url, params={"fields": OFF_PRODUCT_FIELDS})
            if data and data.get("status") == 1:
                return data.get("product")
            return None

    async def fetch_product_world(self, barcode: str) -> dict[str, Any] | None:
        """Fetch a single product from world.openfoodfacts.org (fallback)."""
        product_limiter = _get_product_limiter()
        async with product_limiter:
            url = f"{settings.off_world_base_url}/api/v2/product/{barcode}"
            data = await self._get(url, params={"fields": OFF_PRODUCT_FIELDS})
            if data and data.get("status") == 1:
                return data.get("product")
            return None
