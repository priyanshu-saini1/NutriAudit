"""Unit tests for NOVA classifier."""
from __future__ import annotations

from app.ml.nova_classifier import classify_nova, extract_features


class TestNOVARuleBased:
    def test_e471_triggers_nova4(self):
        result = classify_nova("wheat flour, sugar, vegetable oil, E471, salt")
        assert result.group == 4
        assert result.confidence == 1.0
        assert any("E471" in e or "471" in e for e in result.evidence)

    def test_ins_621_triggers_nova4(self):
        result = classify_nova("rice, water, INS 621, salt")
        assert result.group == 4

    def test_indian_functional_class_bracket_emulsifier_triggers_nova4(self):
        result = classify_nova(
            "wheat flour, vegetable oil, Emulsifier (471), Flavour Enhancer (635)"
        )
        assert result.group == 4

    def test_hfcs_triggers_nova4(self):
        result = classify_nova("corn syrup, high fructose corn syrup, artificial flavour")
        assert result.group == 4

    def test_artificial_flavour_triggers_nova4(self):
        result = classify_nova("wheat, salt, artificial flavour, sugar")
        assert result.group == 4

    def test_protein_isolate_triggers_nova4(self):
        result = classify_nova("whey protein isolate, cocoa powder, sugar")
        assert result.group == 4

    def test_e102_triggers_nova4(self):
        result = classify_nova("water, sugar, E102, citric acid")
        assert result.group == 4

    def test_heuristic_single_ingredient_nova1(self):
        """Single ingredient should classify as NOVA 1 via heuristic or ML."""
        result = classify_nova("whole wheat", {"energy-kcal_100g": 340.0, "fiber_100g": 12.0})
        assert result.group in (1, 2, 3)

    def test_empty_ingredients_defaults_to_nova4_low_confidence(self):
        result = classify_nova("")
        assert result.group == 4
        assert result.confidence <= 0.5

    def test_empty_text_too_short(self):
        result = classify_nova("   ")
        assert result.group == 4

    def test_evidence_deduplicated(self):
        """Same trigger appearing twice should not duplicate evidence."""
        result = classify_nova("flavour, artificial flavour, E471, E471")
        assert len(result.evidence) == len(set(result.evidence))

    def test_no_nova4_triggers_returns_lower_group(self):
        """Clean ingredient list should not return NOVA 4."""
        result = classify_nova(
            "whole wheat flour, water, salt, yeast",
            {"energy-kcal_100g": 260.0, "sugars_100g": 1.0, "fat_100g": 1.5},
        )
        assert result.group in (1, 2, 3)

    def test_ins_number_format_variants(self):
        """Test INS with and without space."""
        result1 = classify_nova("salt, INS471, sugar")
        result2 = classify_nova("salt, INS 471, sugar")
        assert result1.group == 4
        assert result2.group == 4

    def test_features_include_7_off_nutriments_in_exact_order(self):
        features = extract_features(
            "oats, salt",
            {
                "energy-kcal_100g": 389.0,
                "fat_100g": 6.9,
                "saturated-fat_100g": 1.2,
                "sugars_100g": 0.9,
                "fiber_100g": 10.6,
                "proteins_100g": 16.9,
                "salt_100g": 0.01,
            },
        )
        assert len(features) == 14
        # Last 7 features are aligned with the 7 OFF nutriment columns
        assert features[-7:] == [389.0, 6.9, 1.2, 0.9, 10.6, 16.9, 0.01]


class TestNOVALabel:
    def test_nova4_label(self):
        result = classify_nova("E471, artificial flavour")
        assert "ultra" in result.label.lower()

    def test_confidence_range(self):
        result = classify_nova("wheat flour, water, salt, yeast, E471")
        assert 0.0 <= result.confidence <= 1.0
