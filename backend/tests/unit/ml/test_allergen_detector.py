"""Unit tests for allergen detector."""
from __future__ import annotations

from app.ml.allergen_detector import detect_allergens


class TestAllergenDetector:
    def test_detects_wheat_as_gluten(self):
        result = detect_allergens("whole wheat flour, sugar, salt", [])
        assert "gluten" in result

    def test_detects_milk_via_ingredients(self):
        result = detect_allergens("skim milk powder, sugar, cocoa", [])
        assert "milk" in result

    def test_plant_milk_and_cocoa_butter_do_not_trigger_dairy_false_positive(self):
        """Coconut milk and cocoa butter are not dairy allergens."""
        result = detect_allergens("coconut milk, cocoa butter, cane sugar, oat flour", [])
        assert "milk" not in result

    def test_oyster_spelled_correctly_triggers_molluscs(self):
        result = detect_allergens("water, oyster extract, salt", [])
        assert "molluscs" in result

    def test_detects_peanuts(self):
        result = detect_allergens("groundnut oil, salt, spices", [])
        assert "peanuts" in result

    def test_detects_soy(self):
        result = detect_allergens("soya lecithin, wheat flour, sugar", [])
        assert "soybeans" in result

    def test_off_tags_take_priority(self):
        """When OFF tags are present, they should be used."""
        result = detect_allergens("", ["en:milk", "en:gluten"])
        assert "gluten" in result
        assert "milk" in result

    def test_no_allergens_clean_product(self):
        result = detect_allergens("rice, water, salt", [])
        assert result == []

    def test_sesame_detected(self):
        result = detect_allergens("til seeds, wheat flour", [])
        assert "sesame" in result

    def test_sulphites_via_e220(self):
        result = detect_allergens("dried apricots, E220", [])
        assert "sulphites" in result

    def test_result_is_sorted(self):
        result = detect_allergens("milk, wheat, peanuts, eggs", [])
        assert result == sorted(result)

    def test_whey_as_milk_allergen(self):
        result = detect_allergens("whey powder, sugar, cocoa butter", [])
        assert "milk" in result

    def test_maida_as_gluten(self):
        """Indian-specific: maida = refined wheat flour."""
        result = detect_allergens("maida, sugar, ghee", [])
        assert "gluten" in result
