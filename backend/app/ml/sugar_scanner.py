"""Sugar and hidden sugar-alias scanner preserving ingredient-list order."""
from __future__ import annotations

import contextlib
import re
from typing import Any, Literal

from app.models.schemas import SugarResult, SugarSource

# Ordered list checked via span matching; kind='plain' marks sugars clearly named on packs,
# while kind='alias' marks hidden or less-obvious sugar names.
_SUGAR_TERM_SPECS: list[tuple[str, Literal["plain", "alias"], str]] = [
    ("high fructose corn syrup", "alias", r"\bhigh\s+fructose\s+corn\s+syrup\b"),
    ("evaporated cane juice", "alias", r"\bevaporated\s+cane\s+juice\b"),
    ("fruit juice concentrate", "alias", r"\bfruit\s+juice\s+concentrate\b"),
    ("concentrated fruit juice", "alias", r"\bconcentrated\s+fruit\s+juice\b"),
    ("brown rice syrup", "alias", r"\bbrown\s+rice\s+syrup\b"),
    ("barley malt syrup", "alias", r"\bbarley\s+malt\s+syrup\b"),
    ("barley malt extract", "alias", r"\bbarley\s+malt\s+extract\b"),
    ("corn syrup solids", "alias", r"\bcorn\s+syrup\s+solids\b"),
    ("invert sugar syrup", "alias", r"\binvert\s+sugar\s+syrup\b"),
    ("fructose-glucose syrup", "alias", r"\bfructose[-\s]+glucose\s+syrup\b"),
    ("liquid glucose", "alias", r"\bliquid\s+glucose\b"),
    ("glucose syrup", "alias", r"\bglucose\s+syrup\b"),
    ("caramelized sugar", "alias", r"\bcaramel(?:ized|ised)\s+sugar\b"),
    ("coconut sugar", "alias", r"\bcoconut\s+sugar\b"),
    ("refined sugar", "plain", r"\brefined\s+sugar\b"),
    ("powdered sugar", "plain", r"\bpowdered\s+sugar\b"),
    ("agave nectar", "alias", r"\bagave\s+nectar\b"),
    ("invert sugar", "alias", r"\binvert\s+sugar\b"),
    ("invert syrup", "alias", r"\binvert\s+syrup\b"),
    ("agave syrup", "alias", r"\bagave\s+syrup\b"),
    ("maltodextrin", "alias", r"\bmaltodextrin\b"),
    ("malt extract", "alias", r"\bmalt\s+extract\b"),
    ("caster sugar", "plain", r"\bcaster\s+sugar\b"),
    ("brown sugar", "plain", r"\bbrown\s+sugar\b"),
    ("white sugar", "plain", r"\bwhite\s+sugar\b"),
    ("sugar syrup", "plain", r"\bsugar\s+syrup\b"),
    ("maple syrup", "alias", r"\bmaple\s+syrup\b"),
    ("carob syrup", "alias", r"\bcarob\s+syrup\b"),
    ("icing sugar", "plain", r"\bicing\s+sugar\b"),
    ("fruit sugar", "alias", r"\bfruit\s+sugar\b"),
    ("corn syrup", "alias", r"\bcorn\s+syrup\b"),
    ("date syrup", "alias", r"\bdate\s+syrup\b"),
    ("date sugar", "alias", r"\bdate\s+sugar\b"),
    ("cane juice", "alias", r"\bcane\s+juice\b"),
    ("sugar cane", "plain", r"\bsugar\s+cane\b"),
    ("cane sugar", "plain", r"\bcane\s+sugar\b"),
    ("beet sugar", "plain", r"\bbeet\s+sugar\b"),
    ("palm sugar", "alias", r"\bpalm\s+sugar\b"),
    ("rice syrup", "alias", r"\brice\s+syrup\b"),
    ("golden syrup", "alias", r"\bgolden\s+syrup\b"),
    ("oat syrup", "alias", r"\boat\s+syrup\b"),
    ("raw sugar", "plain", r"\braw\s+sugar\b"),
    ("muscovado", "alias", r"\bmuscovado\b"),
    ("trehalose", "alias", r"\btrehalose\b"),
    ("turbinado", "alias", r"\bturbinado\b"),
    ("khandsari", "alias", r"\bkhandsari\b"),
    ("demerara", "alias", r"\bdemerara\b"),
    ("molasses", "alias", r"\bmolasses\b"),
    ("fructose", "alias", r"\bfructose\b"),
    ("dextrose", "alias", r"\bdextrose\b"),
    ("sucrose", "alias", r"\bsucrose\b"),
    ("glucose", "alias", r"\bglucose\b"),
    ("maltose", "alias", r"\bmaltose\b"),
    ("lactose", "alias", r"\blactose\b"),
    ("jaggery", "alias", r"\bjaggery\b"),
    ("shakkar", "alias", r"\bshakkar\b"),
    ("panela", "alias", r"\bpanela\b"),
    ("rapadura", "alias", r"\brapadura\b"),
    ("honey", "alias", r"\bhoney\b"),
    # Exclude "caramel colour (150d)", "caramel flavor", and "caramel salt mix (... color(150d))"
    (
        "caramel",
        "alias",
        r"\bcaramel\b(?!\s*(?:salt\b|colou?r(?:ing)?|flavou?r(?:ing)?|\(\s*(?:ins|e)?\s*150[a-d]?\s*\)))",
    ),
    # Plain "sugar" excluding claims like "no added sugar" / "sugar free"
    (
        "sugar",
        "plain",
        r"(?<!no\s)(?<!no\sadded\s)(?<!without\s)(?<!free\sfrom\s)(?<!free\sof\s)\bsugar\b(?!\s*[-]?\s*free)(?!\s*substitute)",
    ),
]

_COMPILED_SUGARS: list[tuple[str, Literal["plain", "alias"], re.Pattern[str]]] = [
    (term, kind, re.compile(pattern, re.IGNORECASE))
    for term, kind, pattern in _SUGAR_TERM_SPECS
]

SUGAR_ALIASES: list[str] = [term for term, kind, _ in _SUGAR_TERM_SPECS if kind == "alias"]


def _mask_caramel_color_clauses(text: str) -> str:
    """Suppress 'caramel' false positives inside caramel color / 150d clauses."""
    masked = re.sub(
        r"\bcolou?rs?\s*\([^)]*\bcaramel\b[^)]*\)",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    return re.sub(
        r"\bcaramel\b(?=[^.;\n]{0,60}\bcolou?r\s*\(\s*(?:ins|e)?\s*150[a-d]?\s*\))",
        " ",
        masked,
        flags=re.IGNORECASE,
    )


def scan_sugars(ingredients_text: str, nutriments: dict[str, Any]) -> SugarResult:
    """
    Detect plain sugars and hidden sugar aliases in ingredient-list order.
    Longer spans suppress overlapping substrings while preserving true order of appearance.
    """
    cleaned_text = _mask_caramel_color_clauses(ingredients_text) if ingredients_text else ""

    raw_matches: list[tuple[int, int, str, Literal["plain", "alias"]]] = []
    for term, kind, pattern in _COMPILED_SUGARS:
        for match in pattern.finditer(cleaned_text):
            raw_matches.append((match.start(), match.end(), term, kind))

    # Resolve overlapping spans by longest match first, then order by appearance
    raw_matches.sort(key=lambda item: (-(item[1] - item[0]), item[0]))
    accepted_spans: list[tuple[int, int, str, Literal["plain", "alias"]]] = []
    for start, end, term, kind in raw_matches:
        if any(not (end <= s2 or start >= e2) for s2, e2, _, _ in accepted_spans):
            continue
        accepted_spans.append((start, end, term, kind))

    accepted_spans.sort(key=lambda item: item[0])

    seen_terms: set[str] = set()
    sources_found: list[SugarSource] = []
    plain_sugars: list[str] = []
    aliases_found: list[str] = []

    for _, _, term, kind in accepted_spans:
        if term in seen_terms:
            continue
        seen_terms.add(term)
        sources_found.append(SugarSource(term=term, kind=kind))
        if kind == "plain":
            plain_sugars.append(term)
        else:
            aliases_found.append(term)

    total_g: float | None = None
    raw = nutriments.get("sugars_100g")
    if raw is not None:
        with contextlib.suppress(TypeError, ValueError):
            total_g = round(float(raw), 1)

    return SugarResult(
        total_g=total_g,
        aliases_found=aliases_found,
        plain_sugars=plain_sugars,
        sources_found=sources_found,
    )
