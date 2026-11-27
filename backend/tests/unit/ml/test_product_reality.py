"""Unit tests for Reality Summary, Beverage/Solid rules, Veg mark, and top ingredients."""
from __future__ import annotations

from app.ml.product_reality import build_reality_summary, detect_is_beverage, parse_top_ingredients


class TestTopIngredients:
    def test_parses_top_three_ignoring_commas_inside_brackets(self):
        ing = (
            "water, mango pulp (19.5%), sugar, acidity regulators [ins330, ins 331(iii)], "
            "preservatives (ins211, ins202)"
        )
        assert parse_top_ingredients(ing) == ["water", "mango pulp (19.5%)", "sugar"]

    def test_strips_ingredients_prefix_and_handles_nested_parentheses(self):
        ing = "Ingredients: Milk solids, sugar, emulsifier (471) and stabilizers (407, 466, 415)"
        top = parse_top_ingredients(ing)
        assert top[0] == "Milk solids"
        assert top[1] == "sugar"
        assert "407" in top[2]


class TestBeverageVsSolidDetection:
    def test_frooti_mango_drink_is_detected_as_beverage(self):
        assert detect_is_beverage(
            product_name="Frooti",
            category_tag="en:mango-drinks",
            ingredients_text="water, mango pulp (19.5%), sugar, acidity regulators [ins330]",
            nutriments={"energy-kcal_100g": 65.0, "fat_100g": 0.0, "sugars_100g": 15.5},
        )

    def test_vanilla_ice_cream_remains_solid_not_beverage(self):
        assert not detect_is_beverage(
            product_name="Vanilla ice cream",
            category_tag="en:ice-creams",
            ingredients_text="Milk solids, sugar, emulsifier (471), stabilizers (407, 466)",
            nutriments={"energy-kcal_100g": 215.0, "fat_100g": 13.0, "sugars_100g": 20.8},
        )

    def test_instant_drink_powder_mix_is_solid(self):
        assert not detect_is_beverage(
            product_name="Rasna Orange Instant Drink Mix Powder",
            category_tag="en:beverage-preparations",
            ingredients_text="Sugar, citric acid, orange powder",
            nutriments={"sugars_100g": 90.0},
        )


class TestSeverityAndVegMarks:
    def test_liquid_sugar_above_11_25g_is_high_red_and_computes_teaspoons(self):
        summary = build_reality_summary(
            product_name="Frooti",
            category_tag="en:beverages",
            ingredients_text="water, mango pulp (19.5%), sugar, ins110, ins211",
            nutriments={"energy-kcal_100g": 65.0, "fat_100g": 0.0, "sugars_100g": 15.5},
            nova_group=4,
            high_concern_additives=2,
            false_claims=0,
            labels_tags=[],
            analysis_tags=[],
        )
        assert summary.is_beverage is True
        assert summary.unit_basis == "100ml"
        assert summary.sugar_severity == "high"
        assert summary.sugar_teaspoons == 3.9
        assert summary.verdict == "avoid"
        assert summary.veg_status == "veg"

    def test_non_veg_detection_for_egg_or_carmine(self):
        summary_egg = build_reality_summary(
            product_name="Egg Mayo",
            category_tag="en:mayonnaises",
            ingredients_text="Refined oil, egg yolk, vinegar, sugar",
            nutriments={"fat_100g": 70.0},
            nova_group=4,
            high_concern_additives=0,
            false_claims=0,
            labels_tags=[],
            analysis_tags=[],
        )
        assert summary_egg.veg_status == "non_veg"

        summary_eggless = build_reality_summary(
            product_name="Eggless Mayonnaise",
            category_tag="en:mayonnaises",
            ingredients_text="Water, soybean oil, sugar, modified starch, salt",
            nutriments={"fat_100g": 28.0},
            nova_group=4,
            high_concern_additives=0,
            false_claims=0,
            labels_tags=[],
            analysis_tags=[],
        )
        assert summary_eggless.veg_status == "veg"

    def test_clean_whole_food_gets_clean_verdict(self):
        summary = build_reality_summary(
            product_name="Rolled Oats",
            category_tag="en:oats",
            ingredients_text="100% Whole Grain Rolled Oats",
            nutriments={"fat_100g": 6.9, "saturated-fat_100g": 1.2, "sugars_100g": 0.9},
            nova_group=1,
            high_concern_additives=0,
            false_claims=0,
            labels_tags=[],
            analysis_tags=["en:vegan"],
        )
        assert summary.verdict == "clean"
        assert summary.sugar_severity == "none"
        assert summary.veg_status == "veg"
