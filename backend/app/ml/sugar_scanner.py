"""Hidden sugar alias scanner."""
from __future__ import annotations

import contextlib
from typing import Any

from app.models.schemas import SugarResult

SUGAR_ALIASES: list[str] = [
    "high fructose corn syrup",
    "evaporated cane juice",
    "fruit juice concentrate",
    "brown rice syrup",
    "barley malt syrup",
    "corn syrup solids",
    "invert sugar syrup",
    "coconut sugar",
    "liquid glucose",
    "glucose syrup",
    "powdered sugar",
    "agave nectar",
    "invert sugar",
    "invert syrup",
    "agave syrup",
    "maltodextrin",
    "caster sugar",
    "maple syrup",
    "carob syrup",
    "icing sugar",
    "fruit sugar",
    "corn syrup",
    "date sugar",
    "cane juice",
    "sugar cane",
    "cane sugar",
    "beet sugar",
    "palm sugar",
    "rice syrup",
    "golden syrup",
    "oat syrup",
    "raw sugar",
    "trehalose",
    "turbinado",
    "khandsari",
    "demerara",
    "molasses",
    "fructose",
    "dextrose",
    "sucrose",
    "glucose",
    "maltose",
    "lactose",
    "jaggery",
    "caramel",
    "shakkar",
    "panela",
    "rapadura",
    "honey",
]


def scan_sugars(ingredients_text: str, nutriments: dict[str, Any]) -> SugarResult:
    """
    Detect hidden sugar aliases in ingredient list and extract total sugars/100g.
    Longer aliases suppress redundant shorter substring matches.
    """
    text_lower = ingredients_text.lower() if ingredients_text else ""

    found = [alias for alias in SUGAR_ALIASES if alias in text_lower]
    deduped = _deduplicate_aliases(found)

    total_g: float | None = None
    raw = nutriments.get("sugars_100g")
    if raw is not None:
        with contextlib.suppress(TypeError, ValueError):
            total_g = round(float(raw), 1)

    return SugarResult(total_g=total_g, aliases_found=deduped)


def _deduplicate_aliases(aliases: list[str]) -> list[str]:
    sorted_desc = sorted(aliases, key=len, reverse=True)
    result: list[str] = []
    for alias in sorted_desc:
        if not any(alias in longer for longer in result):
            result.append(alias)
    return result
