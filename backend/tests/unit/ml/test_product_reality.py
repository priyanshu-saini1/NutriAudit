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

    def test_lays_top_three_decodes_entities_splits_periods_and_strips_footnotes(self):
        ing = (
            "Potato (83%). Edible Vegetable Oil&quot;.\n\n"
            "*Seasoning (Sugar, lodised Salt, Milk Solids (1.2%), Spices and Condiments, "
            "Maltodextrin, Flavour (Natural and Nature Identical Flavouring Substances), "
            "Cheese Powder (0.3%), Hydrolysed Vegetable Protein, Flavour Enhancers (627, 631), "
            "Edible Vegetable Oil (Palm, Coconut)).\n\n"
            "As flavouring agent.\n\n"
            "To know the specific type of oil used and its saturated fat value, match the symbol "
            "or # with the last character of batch number where ◊ denotes Palmolein and # denotes "
            "Rice Bran Oil."
        )
        assert parse_top_ingredients(ing) == [
            "Potato (83%)",
            "Edible Vegetable Oil",
            "Seasoning",
        ]

    def test_decodes_html_entities_including_broken_quot_tokens(self):
        from app.ml.product_reality import sanitize_label_text

        raw = "Parle Namkeen &quot;Moong Dal&quot; &amp; Edible Oil&quot"
        cleaned = sanitize_label_text(raw)
        assert "&quot" not in cleaned
        assert "&amp" not in cleaned
        assert 'Parle Namkeen "Moong Dal" & Edible Oil' in cleaned

    def test_preserves_certified_organic_ingredient_while_dropping_standalone_note(self):
        assert parse_top_ingredients(
            "*Certified Organic Rolled Oats, Organic Cane Sugar, Sea Salt. "
            "*Certified Organic Ingredients."
        ) == ["Certified Organic Rolled Oats", "Organic Cane Sugar", "Sea Salt"]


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

    def test_lays_with_off_umbrella_category_remains_solid(self):
        assert not detect_is_beverage(
            product_name="Lays american cream onion",
            category_tag="en:plant-based-foods-and-beverages",
            ingredients_text=(
                "Potato (83%). Edible Vegetable Oil. *Seasoning (Sugar, lodised Salt, "
                "Milk Solids (1.2%), Maltodextrin, Flavour Enhancers (627, 631), Coconut)."
            ),
            nutriments={"energy-kcal_100g": 537.0, "fat_100g": 33.1, "sugars_100g": 3.4},
        )

    def test_solid_plural_snacks_bakery_and_spreads_are_not_beverages(self):
        assert not detect_is_beverage(
            product_name="Kinderjoy For Girl",
            category_tag="Wafers",
            ingredients_text="Sugar, palm oil, skim milk powder, wheat flour, cocoa",
            nutriments={"energy-kcal_100g": 550.0, "fat_100g": 32.0},
        )
        assert not detect_is_beverage(
            product_name="Kreams Bourbon",
            category_tag="Biscuits",
            ingredients_text="Wheat flour, sugar, palm oil, cocoa solids",
            nutriments={"energy-kcal_100g": 464.0, "fat_100g": 17.8},
        )
        assert not detect_is_beverage(
            product_name="IHOP, 3 Original Buttermilk Pancake",
            category_tag="en:entrees",
            ingredients_text="Enriched wheat flour, buttermilk, sugar, oil",
            nutriments={"energy-kcal_100g": 429.0, "fat_100g": 17.0},
        )
        assert not detect_is_beverage(
            product_name="Baking Soda",
            category_tag="Bicarbonates of soda",
            ingredients_text="Sodium bicarbonate",
            nutriments={"energy-kcal_100g": 0.0, "fat_100g": 0.0},
        )
        assert not detect_is_beverage(
            product_name="Nutella",
            category_tag="en:produits-a-tartiner-sucres",
            ingredients_text="Sugar, palm oil, hazelnuts, skim milk powder, cocoa",
            nutriments={"energy-kcal_100g": 539.0, "fat_100g": 30.9},
        )

    def test_actual_beverages_with_umbrella_and_specific_tag_stay_beverages(self):
        assert detect_is_beverage(
            product_name="Amul Masti Spiced Buttermilk 200ml",
            category_tag="Buttermilks",
            ingredients_text="Water, curd, salt, spices",
            nutriments={"energy-kcal_100g": 28.5, "fat_100g": 1.5},
        )
        assert detect_is_beverage(
            product_name="Mountain Dew",
            category_tag="en:plant-based-foods-and-beverages, en:cold-drink",
            ingredients_text="Carbonated water, sugar, acidity regulator (330)",
            nutriments={"energy-kcal_100g": 49.0, "fat_100g": 0.0, "sugars_100g": 12.2},
        )
        assert detect_is_beverage(
            product_name="Amul Masala Chaas",
            category_tag="en:buttermilks",
            ingredients_text="Toned milk, water, salt, spices",
            nutriments={"energy-kcal_100g": 30.0, "fat_100g": 1.5},
        )
        assert detect_is_beverage(
            product_name="Basil Seed Mango Drink",
            category_tag="en:fruit-drinks",
            ingredients_text="Water, mango pulp, basil seeds, sugar",
            nutriments={"energy-kcal_100g": 52.0, "fat_100g": 0.0},
        )
        assert not detect_is_beverage(
            product_name="Kitchen King Masala",
            category_tag="en:groceries",
            ingredients_text="Coriander, turmeric, cumin, chilli",
            nutriments={"fat_100g": 2.0},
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

    def test_kelloggs_oats_limit_reason_names_specific_moderate_nutrient(self):
        summary = build_reality_summary(
            product_name="Kellogg's Oats",
            category_tag="Rolled oats",
            ingredients_text="Oats (100%)",
            nutriments={
                "energy-kcal_100g": 379.0,
                "fat_100g": 9.0,
                "saturated-fat_100g": 1.7,
                "sugars_100g": 0.0,
                "salt_100g": 0.0175,
            },
            nova_group=1,
            high_concern_additives=0,
            false_claims=0,
            labels_tags=[],
            analysis_tags=[],
        )
        assert summary.verdict == "limit"
        assert summary.verdict_reason == "Moderate saturated fat"
