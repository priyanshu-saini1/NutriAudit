"""Integration tests for POST /api/v1/audit."""
from __future__ import annotations

import datetime

import httpx
import pytest
import respx
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import AuditCache, ProductCache


class TestAuditEndpoint:
    @pytest.mark.asyncio
    async def test_audit_full_pipeline_caches_in_audit_cache(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
    ):
        db_session.add(
            ProductCache(
                barcode="8901058000290",
                product_name="Maggi Rich Zero Fat Style Noodles",
                brands="Nestle",
                ingredients_text=(
                    "Refined wheat flour (Maida), Palm oil, Salt, Maltodextrin, "
                    "Flavour enhancer (635), Acidity regulator (330), Flavouring"
                ),
                category_tag="en:instant-noodles",
                nutriments={
                    "energy-kcal_100g": 427.0,
                    "fat_100g": 15.7,
                    "saturated-fat_100g": 7.5,
                    "sugars_100g": 2.2,
                    "fiber_100g": 2.4,
                    "proteins_100g": 8.0,
                    "salt_100g": 2.5,
                },
                allergens_tags=["en:gluten"],
                source="seed",
                cached_at=datetime.datetime.now(tz=datetime.UTC),
            )
        )
        await db_session.commit()

        resp = await client.post("/api/v1/audit", json={"barcode": "8901058000290"})
        assert resp.status_code == 200
        data = resp.json()

        assert data["schema_version"] == 5
        assert data["reality"]["unit_basis"] == "100g"
        assert data["reality"]["veg_status"] == "ambiguous"
        assert len(data["reality"]["top_ingredients"]) == 3
        assert data["nova"]["group"] == 4
        assert "maltodextrin" in data["sugars"]["aliases_found"]
        assert "gluten" in data["allergens"]
        additive_codes = {a["ins"] for a in data["additives"]}
        assert "E635" in additive_codes
        assert "E330" in additive_codes

        # Verify persisted in AuditCache
        cached_audit = (
            await db_session.execute(
                select(AuditCache).where(AuditCache.barcode == "8901058000290")
            )
        ).scalar_one_or_none()
        assert cached_audit is not None

        # Second call returns cleanly
        resp2 = await client.post("/api/v1/audit", json={"barcode": "8901058000290"})
        assert resp2.status_code == 200
        assert resp2.json()["nova"]["group"] == 4

    @pytest.mark.asyncio
    async def test_audit_rejects_product_without_ingredients(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
    ):
        db_session.add(
            ProductCache(
                barcode="8901111222333",
                product_name="Mystery Snack",
                brands="Brand",
                ingredients_text="",
                nutriments={},
                source="seed",
                cached_at=datetime.datetime.now(tz=datetime.UTC),
            )
        )
        await db_session.commit()

        resp = await client.post("/api/v1/audit", json={"barcode": "8901111222333"})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    @respx.mock
    async def test_audit_returns_404_when_product_not_found(self, client: AsyncClient):
        respx.get("https://in.openfoodfacts.org/api/v2/product/8900000999888").mock(
            return_value=httpx.Response(404, json={"status": 0})
        )
        resp = await client.post("/api/v1/audit", json={"barcode": "8900000999888"})
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_audit_sanitizes_html_entities_and_refreshes_stale_schema_version(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
    ):
        db_session.add(
            ProductCache(
                barcode="8901491101813",
                product_name="Lays &quot;Cream &amp; Onion&quot;",
                brands="Lay&apos;s",
                ingredients_text=(
                    "Potato (83%). Edible Vegetable Oil&quot;. *Seasoning (Sugar, lodised Salt, "
                    "Milk Solids (1.2%), Maltodextrin, Flavour Enhancers (627, 631), Coconut). "
                    "As flavouring agent. To know the specific type of oil used and its saturated "
                    "fat value, match the symbol or # with the last character of batch number."
                ),
                category_tag="en:plant-based-foods-and-beverages",
                nutriments={
                    "energy-kcal_100g": 537.0,
                    "fat_100g": 33.1,
                    "saturated-fat_100g": 12.5,
                    "sugars_100g": 3.4,
                    "salt_100g": 1.6075,
                },
                allergens_tags=[],
                source="off_in",
                cached_at=datetime.datetime.now(tz=datetime.UTC),
            )
        )
        db_session.add(
            AuditCache(
                barcode="8901491101813",
                audit_json={"schema_version": 3, "stale": True},
                created_at=datetime.datetime.now(tz=datetime.UTC),
            )
        )
        await db_session.commit()

        resp = await client.post("/api/v1/audit", json={"barcode": "8901491101813"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["schema_version"] == 5
        assert data["reality"]["is_beverage"] is False
        assert data["reality"]["unit_basis"] == "100g"
        assert data["reality"]["top_ingredients"] == [
            "Potato (83%)",
            "Edible Vegetable Oil",
            "Seasoning",
        ]
        assert "&quot" not in data["product"]["product_name"]
        assert "&amp" not in data["product"]["product_name"]
        assert "&quot" not in (data["product"]["ingredients_text"] or "")
