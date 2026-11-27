"""Integration tests for /health, /audit/search, and /audit/barcode/{code}."""
from __future__ import annotations

import datetime

import httpx
import pytest
import respx
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import ProductCache


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_returns_ok_and_ram(self, client: AsyncClient):
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["ram_mb"] > 0
        assert body["database"] in {"sqlite", "postgresql"}


class TestSearchEndpoint:
    @pytest.mark.asyncio
    async def test_local_search_ranks_indian_890_barcodes_first(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
    ):
        now = datetime.datetime.now(tz=datetime.UTC)
        db_session.add_all(
            [
                ProductCache(
                    barcode="5000112637922",
                    product_name="Digestive Biscuit UK",
                    brands="McVitie's",
                    ingredients_text="Wheat flour, palm oil, sugar, wholemeal wheat flour",
                    nutriments={"energy-kcal_100g": 480.0},
                    source="off_world",
                    cached_at=now,
                ),
                ProductCache(
                    barcode="8901063150218",
                    product_name="Britannia NutriChoice Digestive Biscuit",
                    brands="Britannia",
                    ingredients_text="Whole wheat flour (atta), edible vegetable oil, sugar",
                    nutriments={"energy-kcal_100g": 465.0},
                    source="seed",
                    cached_at=now,
                ),
            ]
        )
        await db_session.commit()

        resp = await client.get("/api/v1/audit/search", params={"q": "digestive"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["from_cache"] is True
        assert data["live_fallback_used"] is False
        assert data["total"] == 2
        # Indian 890* product comes first
        assert data["results"][0]["barcode"] == "8901063150218"

    @pytest.mark.asyncio
    @respx.mock
    async def test_search_live_0_never_calls_off_even_on_zero_matches(
        self,
        client: AsyncClient,
    ):
        route = respx.get("https://in.openfoodfacts.org/cgi/search.pl").mock(
            return_value=httpx.Response(200, json={"products": []})
        )
        resp = await client.get("/api/v1/audit/search", params={"q": "maggi", "live": 0})
        assert resp.status_code == 200
        assert resp.json()["total"] == 0
        assert not route.called

    @pytest.mark.asyncio
    @respx.mock
    async def test_search_live_1_calls_off_india_filters_ingredients_and_caches(
        self,
        client: AsyncClient,
    ):
        off_route = respx.get("https://in.openfoodfacts.org/cgi/search.pl").mock(
            return_value=httpx.Response(
                200,
                json={
                    "products": [
                        {
                            "code": "8901058847000",
                            "product_name": "Maggi Masala",
                            "brands": "Nestle",
                            "ingredients_text": (
                                "Wheat flour, palm oil, salt, masala spices, INS 635"
                            ),
                            "nutriments": {"energy-kcal_100g": 420, "fat_100g": 15.0},
                            "nova_groups": "4",
                        },
                        {
                            "code": "8900000000001",
                            "product_name": "No Ingredients Product",
                            "brands": "Unknown",
                            "ingredients_text": "",
                            "nutriments": {},
                        },
                    ]
                },
            )
        )

        resp = await client.get("/api/v1/audit/search", params={"q": "maggi", "live": 1})
        assert resp.status_code == 200
        assert off_route.called
        # Verify User-Agent sent
        assert "NutriAudit/" in off_route.calls.last.request.headers["user-agent"]

        body = resp.json()
        assert body["live_fallback_used"] is True
        assert body["total"] == 1
        assert body["results"][0]["barcode"] == "8901058847000"

        # Subsequent keystroke lookup now serves from local product_cache without OFF
        resp_cached = await client.get("/api/v1/audit/search", params={"q": "maggi", "live": 0})
        assert resp_cached.status_code == 200
        assert resp_cached.json()["total"] == 1


class TestBarcodeEndpoint:
    @pytest.mark.asyncio
    async def test_invalid_barcode_returns_422(self, client: AsyncClient):
        resp = await client.get("/api/v1/audit/barcode/abc123")
        assert resp.status_code == 422

    @pytest.mark.asyncio
    @respx.mock
    async def test_indian_890_barcode_misses_india_does_not_fallback_to_world(
        self,
        client: AsyncClient,
    ):
        in_route = respx.get("https://in.openfoodfacts.org/api/v2/product/8901234567890").mock(
            return_value=httpx.Response(404, json={"status": 0})
        )
        world_route = respx.get(
            "https://world.openfoodfacts.org/api/v2/product/8901234567890"
        ).mock(return_value=httpx.Response(404, json={"status": 0}))

        resp = await client.get("/api/v1/audit/barcode/8901234567890")
        assert resp.status_code == 404
        assert in_route.called
        assert not world_route.called

    @pytest.mark.asyncio
    @respx.mock
    async def test_non_890_barcode_falls_back_to_world_and_caches(
        self,
        client: AsyncClient,
    ):
        in_route = respx.get("https://in.openfoodfacts.org/api/v2/product/3017620422003").mock(
            return_value=httpx.Response(404, json={"status": 0})
        )
        world_route = respx.get(
            "https://world.openfoodfacts.org/api/v2/product/3017620422003"
        ).mock(
            return_value=httpx.Response(
                200,
                json={
                    "status": 1,
                    "product": {
                        "product_name": "Nutella",
                        "brands": "Ferrero",
                        "ingredients_text": (
                            "Sugar, palm oil, hazelnuts (13%), skim milk powder, "
                            "cocoa, soya lecithin, vanillin"
                        ),
                        "nutriments": {
                            "energy-kcal_100g": 539,
                            "fat_100g": 30.9,
                            "saturated-fat_100g": 10.6,
                            "sugars_100g": 56.3,
                            "fiber_100g": 3.4,
                            "proteins_100g": 6.3,
                            "salt_100g": 0.107,
                        },
                        "nova_groups": "4",
                        "allergens_tags": ["en:milk", "en:nuts", "en:soybeans"],
                    },
                },
            )
        )

        resp1 = await client.get("/api/v1/audit/barcode/3017620422003")
        assert resp1.status_code == 200
        assert in_route.call_count == 1
        assert world_route.call_count == 1
        assert resp1.json()["source"] == "off_world"
        assert resp1.json()["nova_group"] == 4

        # Second call hits local cache cleanly (no extra HTTP requests)
        resp2 = await client.get("/api/v1/audit/barcode/3017620422003")
        assert resp2.status_code == 200
        assert in_route.call_count == 1
        assert world_route.call_count == 1

    @pytest.mark.asyncio
    @respx.mock
    async def test_stale_cached_product_refreshes_from_off_india(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
    ):
        stale_ts = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(days=10)
        db_session.add(
            ProductCache(
                barcode="8901764012273",
                product_name="Old Name",
                brands="Brand",
                ingredients_text="Carbonated water, sugar, caffeine",
                nutriments={},
                source="off_in",
                cached_at=stale_ts,
            )
        )
        await db_session.commit()

        in_route = respx.get("https://in.openfoodfacts.org/api/v2/product/8901764012273").mock(
            return_value=httpx.Response(
                200,
                json={
                    "status": 1,
                    "product": {
                        "product_name": "Refreshed Product Name",
                        "brands": "Brand",
                        "ingredients_text": "Carbonated water, sugar, acidity regulator (338)",
                        "nutriments": {"energy-kcal_100g": 44, "sugars_100g": 10.6},
                        "nova_groups": "4",
                    },
                },
            )
        )

        resp = await client.get("/api/v1/audit/barcode/8901764012273")
        assert resp.status_code == 200
        assert in_route.called
        assert resp.json()["product_name"] == "Refreshed Product Name"

    @pytest.mark.asyncio
    async def test_search_rejects_single_char_after_trim_and_normalizes_postgres_dsn(
        self,
        client: AsyncClient,
    ):
        resp = await client.get("/api/v1/audit/search", params={"q": " a "})
        assert resp.status_code == 422

        from app.config import normalize_async_database_url

        rewritten = normalize_async_database_url(
            "postgres://u:p@ep-test.neon.tech/neondb?sslmode=require&channel_binding=require"
        )
        assert rewritten.startswith("postgresql+asyncpg://")
        assert "ssl=require" in rewritten
        assert "channel_binding" not in rewritten
