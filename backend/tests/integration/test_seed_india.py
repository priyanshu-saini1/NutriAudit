"""Integration tests for India CSV seed CLI (scripts/seed_india.py)."""
from __future__ import annotations

import datetime
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import ProductCache
from scripts.seed_india import build_header_map, resolve_csv_path, run_seed


class TestSeedPathResolution:
    def test_cli_flag_wins_over_env_and_default(self, monkeypatch):
        monkeypatch.setenv("INDIA_SEED_CSV_PATH", "/tmp/env.csv")
        resolved = resolve_csv_path("D:/custom/cli.csv")
        assert resolved == Path("D:/custom/cli.csv")

    def test_env_var_used_when_cli_not_given(self, monkeypatch):
        monkeypatch.setenv("INDIA_SEED_CSV_PATH", "/tmp/from_env.csv")
        resolved = resolve_csv_path(None)
        assert resolved == Path("/tmp/from_env.csv")

    @pytest.mark.asyncio
    async def test_missing_csv_exits_cleanly_without_crashing(self, tmp_path: Path):
        missing = tmp_path / "does_not_exist.csv"
        summary = await run_seed(missing)
        assert summary.skipped_missing_file is True
        assert summary.upserted == 0


class TestSeedCSVImport:
    def test_modular_header_mapping_supports_aliases(self):
        headers = ["Code", "Name", "Brand", "Ingredients", "Calories_100g", "Extra_Col"]
        mapping = build_header_map(headers)
        assert mapping["barcode"] == "Code"
        assert mapping["product_name"] == "Name"
        assert mapping["brands"] == "Brand"
        assert mapping["ingredients_text"] == "Ingredients"
        assert mapping["energy_kcal_100g"] == "Calories_100g"

    @pytest.mark.asyncio
    async def test_seed_imports_valid_rows_and_skips_invalid(
        self,
        tmp_path: Path,
        async_engine,
        db_session: AsyncSession,
    ):
        csv_file = tmp_path / "india_seed.csv"
        csv_file.write_text(
            "BARCODE,Product_Name,Brands,Ingredients_Text,Category_Tag,Image_Url,"
            "Energy_Kcal_100g,Fat_100g,Saturated_Fat_100g,Sugars_100g,"
            "Fiber_100g,Proteins_100g,Salt_100g,Ignored_Extra\n"
            "8901058000290,Maggi 2-Minute Noodles,Nestle,"
            '"Refined wheat flour (Maida), Palm oil, Salt, '
            'Thickener (508), Flavour enhancer (635)",'
            "en:instant-noodles,https://images.openfoodfacts.org/maggi.jpg,"
            "427,15.7,7.5,2.2,2.4,8.0,2.5,foo\n"
            '8909999000001,,MissingNameBrand,"Sugar, water, salt, wheat flour",,,,,,\n'
            ',MissingBarcode,"Sugar, water, salt, wheat flour",,,,,,\n'
            '8909999000002,EmptyIngredients,Brand,"",,,,,,\n',
            encoding="utf-8",
        )

        summary = await run_seed(csv_file, target_engine=async_engine)
        assert summary.upserted == 1
        assert summary.skipped == 3

        row = (
            await db_session.execute(
                select(ProductCache).where(ProductCache.barcode == "8901058000290")
            )
        ).scalar_one()

        assert row.product_name == "Maggi 2-Minute Noodles"
        assert row.source == "seed"
        # Exact OFF hyphenated nutriments keys preserved
        assert row.nutriments == {
            "energy-kcal_100g": 427.0,
            "fat_100g": 15.7,
            "saturated-fat_100g": 7.5,
            "sugars_100g": 2.2,
            "fiber_100g": 2.4,
            "proteins_100g": 8.0,
            "salt_100g": 2.5,
        }

    @pytest.mark.asyncio
    async def test_seed_is_idempotent_and_preserves_live_off_rows(
        self,
        tmp_path: Path,
        async_engine,
        db_session: AsyncSession,
    ):
        # Pre-existing live OFF entry
        live_product = ProductCache(
            barcode="8901058000290",
            product_name="Maggi Live Name",
            brands="Nestle",
            ingredients_text="Updated live OFF ingredients list with wheat and salt",
            nutriments={"energy-kcal_100g": 430.0},
            source="off_in",
            cached_at=datetime.datetime.now(tz=datetime.UTC),
        )
        db_session.add(live_product)
        await db_session.commit()

        csv_file = tmp_path / "seed.csv"
        csv_file.write_text(
            "barcode,product_name,brands,ingredients_text,category_tag,image_url,"
            "energy_kcal_100g,fat_100g,saturated_fat_100g,sugars_100g,"
            "fiber_100g,proteins_100g,salt_100g\n"
            "8901058000290,Maggi Seed Name,Nestle,"
            '"Old seed ingredients list with wheat and salt",,,427,15.7,7.5,2.2,2.4,8.0,2.5\n'
            "8901491101837,Lays Classic Salted,Lay's,"
            '"Potatoes, Edible Vegetable Oil (Palmolein), Iodised Salt",'
            "en:chips,,536,33.0,15.0,0.4,4.2,6.7,1.4\n",
            encoding="utf-8",
        )

        # First run
        await run_seed(csv_file, target_engine=async_engine)
        # Second run — idempotent
        await run_seed(csv_file, target_engine=async_engine)

        rows = (await db_session.execute(select(ProductCache))).scalars().all()
        assert len(rows) == 2

        by_barcode = {r.barcode: r for r in rows}
        # Existing off_in record should not be downgraded back to seed
        assert by_barcode["8901058000290"].source == "off_in"
        assert by_barcode["8901491101837"].source == "seed"
