"""Unit tests for claim validator (front-of-pack claims + nutrition thresholds)."""
from __future__ import annotations

from app.ml.claim_validator import validate_claims


class TestFrontOfPackClaims:
    def test_low_fat_claim_false_when_fat_exceeds_threshold(self):
        claims = validate_claims(
            nutriments={"fat_100g": 22.0},
            product_name="Crispy Low Fat Baked Chips",
        )
        low_fat = next((c for c in claims if c.claim == "Low Fat"), None)
        assert low_fat is not None
        assert low_fat.verdict == "FALSE"

    def test_low_fat_claim_true_when_fat_within_threshold(self):
        claims = validate_claims(
            nutriments={"fat_100g": 2.5},
            product_name="Low Fat Yogurt",
        )
        low_fat = next((c for c in claims if c.claim == "Low Fat"), None)
        assert low_fat is not None
        assert low_fat.verdict == "TRUE"

    def test_butter_without_low_fat_claim_is_not_falsely_flagged(self):
        claims = validate_claims(
            nutriments={"fat_100g": 81.0},
            product_name="Amul Pasteurised Butter",
            ingredients_text="Milk fat, common salt",
        )
        assert not any(c.claim == "Low Fat" and c.verdict == "FALSE" for c in claims)

    def test_no_added_sugar_false_when_maltodextrin_or_jaggery_present(self):
        claims = validate_claims(
            nutriments={"sugars_100g": 0.4},
            ingredients_text="Oats, maltodextrin, liquid glucose",
            labels_tags=["en:no-added-sugar"],
        )
        sugar_claim = next((c for c in claims if c.claim == "No Added Sugar"), None)
        assert sugar_claim is not None
        assert sugar_claim.verdict == "FALSE"

    def test_no_added_sugar_unverifiable_when_no_data(self):
        claims = validate_claims(
            nutriments={},
            product_name="No Added Sugar Muesli",
        )
        sugar_claim = next((c for c in claims if c.claim == "No Added Sugar"), None)
        assert sugar_claim is not None
        assert sugar_claim.verdict == "UNVERIFIABLE"

    def test_high_protein_false_when_low_protein_pct(self):
        claims = validate_claims(
            nutriments={"proteins_100g": 7.0, "energy-kcal_100g": 480.0},
            product_name="High Protein Bar",
        )
        protein_claim = next((c for c in claims if c.claim == "High Protein"), None)
        assert protein_claim is not None
        assert protein_claim.verdict == "FALSE"

    def test_high_protein_true_when_sufficient(self):
        claims = validate_claims(
            nutriments={"proteins_100g": 25.0, "energy-kcal_100g": 400.0},
            product_name="High Protein Shake",
        )
        protein_claim = next((c for c in claims if c.claim == "High Protein"), None)
        assert protein_claim is not None
        assert protein_claim.verdict == "TRUE"

    def test_natural_claim_false_when_synthetic_additives_present(self):
        claims = validate_claims(
            nutriments={"sugars_100g": 10.0},
            ingredients_text="Water, sugar, E102, E211, artificial flavour",
            product_name="100% Natural Mango Drink",
            labels_tags=["en:natural"],
        )
        natural = next((c for c in claims if c.claim == "Natural / Pure"), None)
        assert natural is not None
        assert natural.verdict == "FALSE"

    def test_sugar_free_false_formats_with_one_decimal(self):
        claims = validate_claims(
            nutriments={"sugars_100g": 14.2},
            product_name="Sugar Free Digestive Biscuits",
        )
        sf = next((c for c in claims if c.claim == "Sugar Free"), None)
        assert sf is not None
        assert sf.verdict == "FALSE"
        assert "14.2g/100g" in sf.reason

    def test_low_sodium_false_when_salt_high(self):
        claims = validate_claims(
            nutriments={"salt_100g": 2.0},
            labels_tags=["en:low-sodium"],
        )
        sodium_claim = next((c for c in claims if c.claim == "Low Sodium"), None)
        assert sodium_claim is not None
        assert sodium_claim.verdict == "FALSE"

    def test_whole_grain_false_when_refined_maida_is_first_ingredient(self):
        claims = validate_claims(
            nutriments={"fiber_100g": 3.0},
            ingredients_text="Refined wheat flour (maida), palmolein oil, sugar, whole wheat (5%)",
            product_name="Whole Grain Multigrain Crackers",
        )
        wg = next((c for c in claims if c.claim == "Whole Grain / Multigrain"), None)
        assert wg is not None
        assert wg.verdict == "FALSE"
