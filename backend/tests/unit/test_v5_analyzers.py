"""Comprehensive unit and integration tests for NutriAudit Phase 2 upgrades."""
from __future__ import annotations

import datetime

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.additive_detector import detect_additives, scan_additives
from app.ml.allergen_detector import detect_allergen_details
from app.ml.claim_validator import compute_claim_audit_status, validate_claims
from app.ml.nova_classifier import classify_nova
from app.ml.product_reality import (
    build_reality_summary,
    detect_is_beverage,
    detect_veg_status,
    parse_top_ingredients,
)
from app.ml.sugar_scanner import scan_sugars
from app.models.product import ProductCache
from app.services.cache import parse_quantity_amount


class TestAdditiveParserUpgrades:
    def test_parses_square_brackets_spaced_roman_and_unbracketed_classes(self):
        krackjack = (
            "Wheat flour, Raising agents [ 503 (ii), 341 (i) ], "
            "Acidity regulators [270,296], Flour treatment agents [223,1101 (ii),1100(i)]"
        )
        codes = {e.ins for e in detect_additives(krackjack)}
        assert {"E503", "E341", "E270", "E296", "E223", "E1101", "E1100"}.issubset(codes)

        kissan = "Contains permitted synthetic food colour 122 and acidity regulator 330"
        jam_codes = {e.ins for e in detect_additives(kissan)}
        assert "E122" in jam_codes
        assert "E330" in jam_codes

    def test_preserves_150d_class_iv_and_ocr_ie102_and_acid_regulators(self):
        scan_coke = scan_additives(
            "Carbonated water, Colour (150d), Acid regulators (338, 331(iii))"
        )
        by_ins = {e.ins: e for e in scan_coke.entries}
        assert "E150D" in by_ins
        assert by_ins["E150D"].concern == "medium"
        assert "E338" in by_ins
        assert "E331" in by_ins

        barfi = detect_additives(
            "Sugar syrup, milk solids, preservative (E223), Permitted colour (IE102)"
        )
        barfi_ins = {e.ins for e in barfi}
        assert {"E223", "E102"}.issubset(barfi_ins)

    def test_groups_or_alternatives_and_flags_unknown_codes_with_reconciliation(self):
        scan = scan_additives(
            "Wheat flour, Emulsifier (E471 or E472), Permitted additive (INS 999), E330"
        )
        by_ins = {e.ins: e for e in scan.entries}
        assert by_ins["E471"].presence == "alternative"
        assert by_ins["E472"].presence == "alternative"
        assert by_ins["E471"].alternative_group == by_ins["E472"].alternative_group
        assert by_ins["INS 999"].concern == "unknown"
        assert "INS 999" in scan.summary.unknown_codes
        assert scan.summary.has_alternatives is True
        assert scan.summary.declared_count == 3  # 2 confirmed (E330, INS 999) + 1 alt pair

    def test_ignores_vitamin_e_mg_false_positive_and_expands_ranges(self):
        entries = detect_additives("Rolled oats, Vitamin E 100mg, Stabilizers (450-452)")
        ins = {e.ins for e in entries}
        assert "E100" not in ins
        assert {"E450", "E451", "E452"}.issubset(ins)


class TestSugarAndAllergenUpgrades:
    def test_preserves_ingredient_order_includes_plain_sugar_and_skips_caramel_color(self):
        parle = "REFINED WHEAT FLOUR, SUGAR, PALM OIL, INVERT SUGAR SYRUP (SUGAR, CITRIC ACID)"
        res = scan_sugars(parle, {"sugars_100g": 25.5})
        assert [s.term for s in res.sources_found] == ["sugar", "invert sugar syrup"]
        assert res.plain_sugars == ["sugar"]
        assert res.aliases_found == ["invert sugar syrup"]

        coke_zero = scan_sugars(
            "Carbonated water, Colour (150d Caramel colour), Aspartame",
            {"sugars_100g": 0.0},
        )
        assert "caramel" not in coke_zero.aliases_found

    def test_separates_confirmed_allergens_from_shared_equipment_traces(self):
        confirmed, traces = detect_allergen_details(
            "Milk solids, pectin. Manufactured in a facility that also processes nuts & sesame",
            [],
            additive_codes=["E223"],
        )
        assert "milk" in confirmed
        assert "sulphites" in confirmed
        assert "nuts" not in confirmed
        assert "nuts" in traces
        assert "sesame" in traces


class TestRealityNovaClaimAndPortionUpgrades:
    def test_top_ingredients_handles_mixed_nested_brackets_and_section_prefixes(self):
        barfi = (
            "Sugar syrup and [(water (48.25%), sugar (29.88%), liquid glucose))], "
            "Milk Solids, Refined Wheat Flour"
        )
        assert parse_top_ingredients(barfi) == [
            "Sugar syrup",
            "Milk Solids",
            "Refined Wheat Flour",
        ]

        noodles = (
            "Noodles : Refined wheat flour, Palm oil, Salt. "
            "Allergen information:Contains wheat"
        )
        assert parse_top_ingredients(noodles) == ["Refined wheat flour", "Palm oil", "Salt"]

    def test_liquid_milk_is_beverage_while_dairy_butter_stays_solid(self):
        assert detect_is_beverage(
            "Amul Taaza Milky Milk",
            "en:dairies, en:milks, en:whole-milks",
            "Pasteurised toned milk",
            {"energy-kcal_100g": 58.0, "fat_100g": 3.0},
        )
        assert not detect_is_beverage(
            "Amul Pasteurised Butter",
            "en:dairies, en:butters",
            "Milk fat, salt",
            {"energy-kcal_100g": 722.0, "fat_100g": 80.0},
        )

    def test_tristate_veg_status_never_contradicts_ambiguous_warning(self):
        status, note = detect_veg_status(
            "Wheat flour, Flavour enhancer (635), Emulsifier (471)",
            labels_tags=[],
            analysis_tags=[],
        )
        assert status == "ambiguous"
        assert note is not None

        veg_status, veg_note = detect_veg_status(
            "Wheat flour, Emulsifier (471)",
            labels_tags=["en:vegetarian"],
            analysis_tags=[],
        )
        assert veg_status == "veg"
        assert veg_note is None

    def test_nova_deduplicates_flavours_and_does_not_mislabelfour_clean_yogurt(self):
        bis = classify_nova(
            "Wheat flour, artificial flavour, nature-identical flavouring substance, E471"
        )
        assert bis.group == 4
        assert "Added flavouring" not in bis.evidence
        assert "Artificial flavouring" in bis.evidence

        yogurt = classify_nova(
            "Pasteurised toned milk, milk solids, pectin, active live cultures",
            {"energy-kcal_100g": 90.0, "fat_100g": 3.0, "sugars_100g": 4.2, "proteins_100g": 6.0},
        )
        assert yogurt.group <= 3

    def test_coke_zero_claims_and_quantity_parsing(self):
        claims = validate_claims(
            {"sugars_100g": 0.0},
            "Water, Aspartame, Acesulfame K",
            "Coke Zero",
        )
        assert any(c.claim == "Sugar Free" and c.verdict == "TRUE" for c in claims)
        assert compute_claim_audit_status([], None, {}) == "unavailable"
        assert (
            compute_claim_audit_status([], "Rolled oats", {"energy-kcal_100g": 370})
            == "none_detected"
        )

        assert parse_quantity_amount("1 biscuit (12.5g)") == (12.5, "g")
        assert parse_quantity_amount("200 ml") == (200.0, "ml")
        assert parse_quantity_amount("4 x 75 g") == (300.0, "g")
        assert parse_quantity_amount("1 bowl") == (None, None)

    def test_infant_formula_gets_pediatric_context_instead_of_adult_snack_avoid(self):
        summary = build_reality_summary(
            product_name="Nestle Lactogen 1 Infant Formula Powder",
            category_tag="en:baby-foods",
            ingredients_text="Milk solids, maltodextrin, vegetable oil, lactose, soya lecithin",
            nutriments={"sugars_100g": 57.9, "fat_100g": 21.0, "saturated-fat_100g": 9.0},
            nova_group=4,
            high_concern_additives=0,
            false_claims=0,
            labels_tags=[],
            analysis_tags=[],
        )
        assert summary.category_context == "infant_formula"
        assert "Avoid Daily Use" not in summary.verdict_label
        assert summary.plain_summary != ""


class TestPhase2AuditApiEndpoints:
    @pytest.mark.asyncio
    async def test_partial_nutrition_only_product_and_estimated_sodium_flag(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
    ):
        db_session.add(
            ProductCache(
                barcode="8901234500011",
                product_name="Sparse Nutrition Snack",
                brands="Brand",
                ingredients_text=None,
                nutriments={"energy-kcal_100g": 375.0, "salt_100g": 4.0},
                serving_size="25g",
                package_quantity="100g",
                source="off_world",
                cached_at=datetime.datetime.now(tz=datetime.UTC),
            )
        )
        await db_session.commit()

        resp = await client.post("/api/v1/audit", json={"barcode": "8901234500011"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data_quality"]["is_partial"] is True
        assert body["data_quality"]["confidence_tier"] == "low"
        assert body["macros"]["sodium_is_estimated"] is True
        assert body["portions"]["per_serving"]["sodium_mg"] == 400.0
        assert body["claim_audit_status"] == "none_detected"

    @pytest.mark.asyncio
    async def test_manual_audit_endpoint(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/audit/manual",
            json={
                "product_name": "Homemade Spiced Drink",
                "ingredients_text": "Water, mango pulp, sugar, food colour 122",
                "is_beverage": True,
                "serving_size": "200ml",
                "sugars_g": 15.0,
                "sodium_mg": 30.0,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["product"]["barcode"] == "manual"
        assert body["reality"]["unit_basis"] == "100ml"
        assert body["macros"]["sodium_is_estimated"] is False
        assert any(a["ins"] == "E122" for a in body["additives"])
        assert body["portions"]["per_serving"]["sugars_g"] == 30.0

        bad = await client.post(
            "/api/v1/audit/manual",
            json={"product_name": "Empty", "ingredients_text": ""},
        )
        assert bad.status_code == 422
