"""Unit tests for additive detector."""
from __future__ import annotations

from app.ml.additive_detector import detect_additives


class TestAdditiveDetector:
    def test_detects_e471(self):
        entries = detect_additives("wheat flour, sugar, vegetable oil, E471")
        codes = [e.ins for e in entries]
        assert "E471" in codes

    def test_detects_e621_msg(self):
        entries = detect_additives("rice, E621, salt")
        codes = [e.ins for e in entries]
        assert "E621" in codes

    def test_detects_ins_format(self):
        entries = detect_additives("corn starch, INS 471, salt")
        codes = [e.ins for e in entries]
        assert "E471" in codes

    def test_detects_indian_functional_class_bracket_codes(self):
        """Indian FSSAI labels write 'Acidity Regulator (330)', 'Flavour Enhancers (627, 631)'."""
        entries = detect_additives(
            "Wheat flour, Acidity Regulators (330, 331), "
            "Flavour Enhancers (627, 631), Emulsifier (471), Raising Agents (500(ii))"
        )
        codes = {e.ins for e in entries}
        assert {"E330", "E627", "E631", "E471", "E500"}.issubset(codes)

    def test_detects_plural_stabilizers_without_agents_suffix(self):
        """Matches real Amul label phrasing: 'stabilizers (407, 466, 415, 412)'."""
        entries = detect_additives(
            "Milk solids, sugar, emulsifier (471) and stabilizers (407, 466, 415, 412)"
        )
        codes = {e.ins for e in entries}
        assert {"E471", "E407", "E466", "E415", "E412"}.issubset(codes)

    def test_detects_e102_high_concern(self):
        entries = detect_additives("water, E102, citric acid")
        high = [e for e in entries if e.concern == "high"]
        assert any(e.ins == "E102" for e in high)

    def test_safe_additive_e300_vitamin_c(self):
        entries = detect_additives("apple juice, E300")
        none_concern = [e for e in entries if e.concern == "none"]
        assert any(e.ins == "E300" for e in none_concern)

    def test_sorted_by_concern_high_first(self):
        entries = detect_additives("E300, E471, E102")
        concerns = [e.concern for e in entries]
        order = {"high": 0, "medium": 1, "low": 2, "none": 3}
        for i in range(len(concerns) - 1):
            assert order[concerns[i]] <= order[concerns[i + 1]]

    def test_empty_ingredients(self):
        assert detect_additives("") == []

    def test_no_additives_in_clean_product(self):
        entries = detect_additives("whole wheat flour, water, salt, yeast")
        assert entries == []

    def test_e951_aspartame_has_note(self):
        entries = detect_additives("water, aspartame, E951")
        e951 = next((e for e in entries if e.ins == "E951"), None)
        assert e951 is not None
        assert e951.note is not None

    def test_duplicate_enumber_not_duplicated(self):
        """E471 mentioned twice should produce exactly one entry."""
        entries = detect_additives("E471, vegetable oil, E471")
        e471_entries = [e for e in entries if e.ins == "E471"]
        assert len(e471_entries) == 1
