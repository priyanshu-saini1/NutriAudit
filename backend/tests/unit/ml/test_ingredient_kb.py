"""Unit tests for ingredients_db KB, 22-feature extraction, and category_clf integration."""
from __future__ import annotations

from app.ml.category_clf import predict_category
from app.ml.ingredient_kb import (
    extract_nova_engineered_features,
    find_avoid_ingredients,
    get_ingredient_kb,
)
from app.ml.nova_classifier import classify_nova


class TestIngredientKBAndModelBundle:
    def test_loads_8752_entries_from_ingredients_db(self):
        kb = get_ingredient_kb()
        assert len(kb) > 8000
        assert "acacia gum" in kb
        assert kb["acacia gum"].additive_risk == "safe"

    def test_extracts_22_aligned_features_with_penalties_and_macros(self):
        feats = extract_nova_engineered_features(
            "3 musketeers, high fructose corn syrup, sugar",
            {
                "energy-kcal_100g": 420.0,
                "fat_100g": 12.0,
                "saturated-fat_100g": 7.0,
                "sugars_100g": 55.0,
                "fiber_100g": 1.0,
                "proteins_100g": 3.0,
                "salt_100g": 0.4,
            },
        )
        assert len(feats) == 22
        assert feats[0] == 3.0  # ingredient_count
        assert feats[3] >= 1.0  # avoid_count
        assert feats[-7:] == [420.0, 12.0, 7.0, 55.0, 1.0, 3.0, 0.4]

    def test_find_avoid_ingredients_returns_records(self):
        avoid = find_avoid_ingredients("water, 4-hexylresorcinol, sugar")
        assert len(avoid) == 1
        assert avoid[0].additive_risk == "avoid"

    def test_category_classifier_distinguishes_beverage_from_ice_cream(self):
        assert predict_category("Frooti Mango Drink", "water, mango pulp, sugar") == (
            "sweetened beverages"
        )
        assert predict_category("Vanilla ice cream", "milk solids, sugar, E471") == "ice cream"

    def test_nova_lgbm_classifies_whole_oats_as_1_and_salted_chips_as_3(self):
        oats = classify_nova(
            "Whole grain rolled oats",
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
        assert oats.group == 1

        chips = classify_nova(
            "Potatoes, sunflower oil, sea salt",
            {
                "energy-kcal_100g": 536.0,
                "fat_100g": 33.0,
                "saturated-fat_100g": 3.5,
                "sugars_100g": 0.4,
                "fiber_100g": 4.2,
                "proteins_100g": 6.7,
                "salt_100g": 1.4,
            },
        )
        assert chips.group == 3
