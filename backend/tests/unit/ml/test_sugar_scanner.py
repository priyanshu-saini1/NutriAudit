"""Unit tests for sugar alias scanner."""
from __future__ import annotations

from app.ml.sugar_scanner import scan_sugars


class TestSugarScanner:
    def test_detects_hfcs(self):
        result = scan_sugars("wheat flour, high fructose corn syrup, salt", {})
        assert "high fructose corn syrup" in result.aliases_found

    def test_detects_maltodextrin(self):
        result = scan_sugars("rice starch, maltodextrin, vitamin B", {})
        assert "maltodextrin" in result.aliases_found

    def test_detects_liquid_glucose_indian_alias(self):
        result = scan_sugars("sugar, liquid glucose, cocoa solids", {})
        assert "liquid glucose" in result.aliases_found

    def test_no_aliases_in_clean_product(self):
        result = scan_sugars("whole wheat flour, water, salt, yeast", {})
        assert result.aliases_found == []

    def test_extracts_total_sugars_from_nutriments(self):
        result = scan_sugars("sugar, salt", {"sugars_100g": "18.5"})
        assert result.total_g == 18.5

    def test_null_nutriments_sugar(self):
        result = scan_sugars("sugar, salt", {})
        assert result.total_g is None

    def test_deduplication_longer_match_wins(self):
        """'corn syrup' should not appear separately if 'high fructose corn syrup' already found."""
        result = scan_sugars("high fructose corn syrup, corn syrup solids", {})
        aliases = result.aliases_found
        assert "corn syrup" not in aliases
        assert "high fructose corn syrup" in aliases

    def test_case_insensitive_match(self):
        result = scan_sugars("FRUCTOSE, Glucose, MALTOSE", {})
        assert len(result.aliases_found) >= 2

    def test_jaggery_detected(self):
        result = scan_sugars("whole wheat, jaggery, ghee", {})
        assert "jaggery" in result.aliases_found

    def test_molasses_detected(self):
        result = scan_sugars("flour, molasses, salt", {})
        assert "molasses" in result.aliases_found
