"""
INS/E-number additive detector tailored for Indian FSSAI & international labels.
Parses E/INS prefixes, OCR 'IE' prefixes, square/round bracketed functional groups,
spaces before Roman numerals, letter sub-variants (e.g. 150d), ranges, 'X or Y'
alternatives, unbracketed functional numbers, and unmapped unknown INS codes.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.models.schemas import AdditiveEntry, AdditiveSummary

_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "additives_db.json"

_CONCERN_ORDER = {"high": 0, "medium": 1, "unknown": 2, "low": 3, "none": 4}

_MIN_INS = 100
_MAX_INS = 1599

_UNIT_EXCLUSION = r"(?!\s*(?:%|mg|mcg|ug|iu|gm?s?|kg|ml|litres?|liters?|l|kcal)\b)"
_VITAMIN_EXCLUSION = r"(?<!vitamin\s)(?<!vit\.\s)(?<!vit\s)"

_CODE_PART = r"\d{3,4}(?:\s*\([ivx]+\)|[a-z])?"

_ENUMBER_RE = re.compile(
    rf"{_VITAMIN_EXCLUSION}\bE[\s-]?({_CODE_PART})\b{_UNIT_EXCLUSION}",
    re.IGNORECASE,
)
_IENUMBER_RE = re.compile(
    rf"\bI\.?E[\s.-]?({_CODE_PART})\b{_UNIT_EXCLUSION}",
    re.IGNORECASE,
)
_INS_RE = re.compile(
    rf"\bINS[\s.:-]*({_CODE_PART})\b{_UNIT_EXCLUSION}",
    re.IGNORECASE,
)

_FUNCTIONAL_CLASS_WORDS = (
    r"acidity\s+regulators?|acid\s+regulators?|acidifiers?|acidulants?|"
    r"emulsifying\s+salts?|emulsifiers?|emulsifying\s+agents?|"
    r"stabilis(?:ers?|ing)(?:\s*agents?)?|stabiliz(?:ers?|ing)(?:\s*agents?)?|"
    r"(?:class\s+(?:i{1,3}|[12])\s+)?preservatives?|"
    r"thickeners?|thickening\s+agents?|gelling\s+agents?|"
    r"flavour\s+enhancers?|flavor\s+enhancers?|"
    r"raising\s+agents?|leavening\s+agents?|"
    r"antioxidants?|humectants?|sequestrants?|firming\s+agents?|bulking\s+agents?|"
    r"anti[-\s]?caking\s+agents?|flour\s+treatment\s+agents?|dough\s+conditioners?|"
    r"glazing\s+agents?|foaming\s+agents?|anti[-\s]?foaming\s+agents?|"
    r"artificial\s+sweeteners?|sweeteners?|polyols?|"
    r"(?:permitted\s+)?(?:synthetic\s+|natural\s+)?food\s+colou?rs?|colou?rs?|colou?ring(?:\s+agents?)?"
)

_PAREN_INNER = r"(?:[^()]|\([^()]*\)){1,180}"
_BRACKET_INNER = r"[^\[\]]{1,180}"

_FUNCTIONAL_BRACKET_RE = re.compile(
    rf"\b(?P<func>{_FUNCTIONAL_CLASS_WORDS})\s*"
    rf"(?:\((?P<paren>{_PAREN_INNER})\)|\[(?P<bracket>{_BRACKET_INNER})\])",
    re.IGNORECASE,
)

_FUNCTIONAL_UNBRACKETED_RE = re.compile(
    rf"\b(?P<func>{_FUNCTIONAL_CLASS_WORDS})\s*[:\-]?\s*"
    rf"(?P<codes>(?:(?:INS|E|I\.?E)\s*[:-]?\s*)?{_CODE_PART}{_UNIT_EXCLUSION}"
    rf"(?:\s*(?:,|;|and|&|or|/|-)\s*(?:(?:INS|E|I\.?E)\s*[:-]?\s*)?{_CODE_PART}{_UNIT_EXCLUSION})*)",
    re.IGNORECASE,
)

# Standalone brackets/parens: '[ 503 (ii), 341 (i) ]', '[270,296]', '(150d)', '(500(ii))'
_ANY_GROUP_RE = re.compile(
    rf"\((?P<paren>{_PAREN_INNER})\)|\[(?P<bracket>{_BRACKET_INNER})\]"
)
_STANDALONE_OR_RE = re.compile(
    rf"\b(?P<a>(?:(?:INS|E)\s*[:-]?\s*)?{_CODE_PART}){_UNIT_EXCLUSION}"
    rf"\s+(?:or|/)\s+"
    rf"(?P<b>(?:(?:INS|E)\s*[:-]?\s*)?{_CODE_PART}){_UNIT_EXCLUSION}",
    re.IGNORECASE,
)
_RANGE_RE = re.compile(r"\b(\d{3,4})\s*[-–]\s*(\d{3,4})\b")
_INNER_TOKEN_RE = re.compile(
    rf"\b(?:(?:INS|I\.?E|E)[\s.:-]*)?({_CODE_PART})\b{_UNIT_EXCLUSION}",
    re.IGNORECASE,
)
_NON_ADDITIVE_CONTEXT_RE = re.compile(
    r"(?:net\s*wt|weight|qty|batch|lot|mrp|pack\s*of|servings?|approx|tel|phone|call)\s*[:.-]?\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class AdditiveScanResult:
    entries: list[AdditiveEntry]
    summary: AdditiveSummary


@lru_cache(maxsize=1)
def load_additives_db() -> dict[str, dict[str, Any]]:
    """Load additive reference metadata from the single JSON source of truth."""
    raw = json.loads(_DB_PATH.read_text(encoding="utf-8"))
    return {str(k).upper(): dict(v) for k, v in raw.items()}


ADDITIVES: dict[str, dict[str, Any]] = load_additives_db()
INS_TO_E: dict[str, str] = {code.removeprefix("E"): code for code in ADDITIVES}


def _compile_alias_patterns() -> list[tuple[str, re.Pattern[str]]]:
    pairs: list[tuple[str, re.Pattern[str]]] = []
    for key, meta in ADDITIVES.items():
        for alias in meta.get("aliases") or []:
            pattern = re.compile(rf"\b{re.escape(str(alias))}\b", re.IGNORECASE)
            pairs.append((key, pattern))
    return pairs


_ALIAS_PATTERNS: list[tuple[str, re.Pattern[str]]] = _compile_alias_patterns()


def _normalize_raw_code(raw_code: str) -> tuple[str, int] | None:
    """Clean '503 (ii)' or 'INS 150d' -> ('503(II)', 503) if in valid INS bounds (100..1599)."""
    cleaned = re.sub(r"\s+", "", raw_code).upper()
    cleaned = re.sub(r"^(?:INS|IE|E)", "", cleaned)
    digits_match = re.match(r"^(\d{3,4})", cleaned)
    if not digits_match:
        return None
    num = int(digits_match.group(1))
    if not (_MIN_INS <= num <= _MAX_INS):
        return None
    return cleaned, num


def _resolve_code(raw_code: str) -> str | None:
    """Resolve raw numeric/alphanumeric code (e.g. '150D', '471', '500(ii)') to ADDITIVES key."""
    normalized = _normalize_raw_code(raw_code)
    if normalized is None:
        return None
    cleaned, _ = normalized

    # Strip Roman sub-numeral first when checking exact alphanumeric key (e.g. '150D' -> 'E150D')
    without_roman = re.sub(r"\([IVX]+\)", "", cleaned)
    if f"E{without_roman}" in ADDITIVES:
        return f"E{without_roman}"

    base_digits = re.sub(r"[A-Z]+$", "", without_roman)
    if base_digits in INS_TO_E:
        return INS_TO_E[base_digits]
    return None


def _friendly_function_label(func_raw: str | None) -> str:
    if not func_raw:
        return "Declared food additive"
    cleaned = re.sub(r"\s+", " ", func_raw.strip()).lower()
    mapping = (
        ("flour treatment", "Flour treatment agent"),
        ("dough conditioner", "Flour treatment agent"),
        ("acidity regulator", "Acidity regulator"),
        ("acid regulator", "Acidity regulator"),
        ("acidifier", "Acidity regulator"),
        ("acidulant", "Acidity regulator"),
        ("raising", "Raising agent"),
        ("leavening", "Raising agent"),
        ("emulsif", "Emulsifier"),
        ("stabil", "Stabilizer"),
        ("preserv", "Preservative"),
        ("thicken", "Thickener"),
        ("gelling", "Gelling agent"),
        ("flavour enhancer", "Flavor enhancer"),
        ("flavor enhancer", "Flavor enhancer"),
        ("antioxidant", "Antioxidant"),
        ("anti-caking", "Anti-caking agent"),
        ("anticaking", "Anti-caking agent"),
        ("anti caking", "Anti-caking agent"),
        ("sweetener", "Sweetener"),
        ("colou", "Color"),
        ("humectant", "Humectant"),
        ("sequestrant", "Sequestrant"),
        ("bulking", "Bulking agent"),
        ("glazing", "Glazing agent"),
    )
    for needle, label in mapping:
        if needle in cleaned:
            return label
    return func_raw.strip().capitalize()


def _is_pure_additive_bracket(content: str, prefix_context: str) -> bool:
    """Return True if a standalone bracket/paren exclusively encodes INS/E codes."""
    if _NON_ADDITIVE_CONTEXT_RE.search(prefix_context):
        return False
    if "%" in content:
        return False

    stripped = re.sub(r"\(\s*[ivx]+\s*\)", "", content, flags=re.IGNORECASE)
    # Remove additive markers, numbers, letter suffixes attached to digits, and connectors
    residual = re.sub(r"\b(?:INS|I\.?E|E)\b", " ", stripped, flags=re.IGNORECASE)
    residual = re.sub(r"\b\d{3,4}[a-z]?\b", " ", residual, flags=re.IGNORECASE)
    residual = re.sub(r"\b(?:and|or)\b", " ", residual, flags=re.IGNORECASE)
    residual = re.sub(r"[,;&/\-\s]+", "", residual)
    if residual:
        return False

    nums = [int(m.group(1)) for m in re.finditer(r"\b(\d{3,4})[a-z]?\b", stripped, re.IGNORECASE)]
    if not nums or any(not (_MIN_INS <= n <= _MAX_INS) for n in nums):
        return False
    # Single bare integer without INS/E/Roman/letter prefix is too ambiguous alone
    has_code_marker = re.search(
        r"(?:\bINS|\bE\s*\d|\bIE\s*\d|\(\s*[ivx]+\s*\)|\d{3,4}[a-z]\b)",
        content,
        re.IGNORECASE,
    )
    return not (len(nums) == 1 and not has_code_marker)


def _expand_ranges(fragment: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        start, end = int(match.group(1)), int(match.group(2))
        if _MIN_INS <= start < end <= _MAX_INS and (end - start) <= 6:
            return ", ".join(str(code) for code in range(start, end + 1))
        return match.group(0)

    return _RANGE_RE.sub(_replace, fragment)


def _extract_codes_from_clause(
    clause_text: str,
    func_label: str | None,
    default_prefix: str = "INS",
) -> list[tuple[str, str, str | None, bool]]:
    """Return list of (storage_key, raw_display, func_label, is_known) from a clause."""
    expanded = _expand_ranges(clause_text)
    found: list[tuple[str, str, str | None, bool]] = []
    for match in _INNER_TOKEN_RE.finditer(expanded):
        raw_full = match.group(0).strip()
        token = match.group(1)
        normalized = _normalize_raw_code(token)
        if normalized is None:
            continue
        cleaned, _ = normalized
        resolved = _resolve_code(cleaned)
        if resolved is not None:
            found.append((resolved, raw_full, func_label, True))
        else:
            prefix = "E" if raw_full.upper().startswith("E") or default_prefix == "E" else "INS "
            unknown_key = f"UNKNOWN:{cleaned}"
            display_code = f"{prefix}{cleaned}".strip()
            found.append((unknown_key, display_code, func_label, False))
    return found


def scan_additives(ingredients_text: str) -> AdditiveScanResult:
    """
    Scan ingredient text for all E/INS codes and unambiguous chemical names.
    Reconciles declared codes with detected entries, preserves 'or' alternative grouping,
    and flags unmapped INS/E codes instead of dropping them.
    """
    if not ingredients_text:
        return AdditiveScanResult(entries=[], summary=AdditiveSummary())

    confirmed: dict[str, tuple[str, str | None]] = {}
    alternatives: dict[str, tuple[str, str | None, str]] = {}
    alt_spans: list[tuple[int, int]] = []
    alt_counter = 0

    def _in_alt_span(start: int, end: int) -> bool:
        return any(s <= start and end <= e for s, e in alt_spans)

    def _record_confirmed(key: str, raw_display: str, func_label: str | None) -> None:
        if key not in confirmed:
            confirmed[key] = (raw_display, func_label)
        elif func_label and confirmed[key][1] is None:
            confirmed[key] = (confirmed[key][0], func_label)

    def _record_group_fragment(
        fragment: str,
        func_label: str | None,
        base_offset: int = 0,
    ) -> None:
        nonlocal alt_counter
        cursor = 0
        for raw_segment in re.split(r"(?i)([,;]|&|\band\b)", fragment):
            seg_start = base_offset + cursor
            seg_end = seg_start + len(raw_segment)
            cursor += len(raw_segment)
            stripped = raw_segment.strip()
            if not stripped or re.fullmatch(r"[,;&]|and", stripped, re.IGNORECASE):
                continue
            has_or = bool(re.search(r"\bor\b|/", stripped, re.IGNORECASE))
            items = _extract_codes_from_clause(stripped, func_label)
            if not items:
                continue
            distinct_keys = list(dict.fromkeys(item[0] for item in items))
            if has_or and len(distinct_keys) >= 2:
                alt_counter += 1
                group_id = f"alt-{alt_counter}"
                alt_spans.append((seg_start, seg_end))
                for key, raw_display, flabel, _ in items:
                    alternatives.setdefault(key, (raw_display, flabel, group_id))
            else:
                for key, raw_display, flabel, _ in items:
                    _record_confirmed(key, raw_display, flabel)

    # 1. Explicit standalone "X or Y" outside/across text
    for match in _STANDALONE_OR_RE.finditer(ingredients_text):
        _record_group_fragment(
            f"{match.group('a')} or {match.group('b')}",
            None,
            base_offset=match.start(),
        )

    # 2. Functional-class bracketed lists: "Raising agents [INS 503(ii), 500(ii)]"
    for match in _FUNCTIONAL_BRACKET_RE.finditer(ingredients_text):
        func_label = _friendly_function_label(match.group("func"))
        group_name = "paren" if match.group("paren") is not None else "bracket"
        inner = match.group(group_name) or ""
        _record_group_fragment(inner, func_label, base_offset=match.start(group_name))

    # 3. Unbracketed functional class lists: "Food Colour 122, Acidity Regulator 330"
    for match in _FUNCTIONAL_UNBRACKETED_RE.finditer(ingredients_text):
        func_label = _friendly_function_label(match.group("func"))
        _record_group_fragment(
            match.group("codes"),
            func_label,
            base_offset=match.start("codes"),
        )

    # 4. Standalone pure-code brackets like '[ 503 (ii), 341 (i) ]', '[270,296]', '(150d)'
    for match in _ANY_GROUP_RE.finditer(ingredients_text):
        group_name = "paren" if match.group("paren") is not None else "bracket"
        inner = match.group(group_name) or ""
        prefix = ingredients_text[max(0, match.start() - 30) : match.start()]
        if _is_pure_additive_bracket(inner, prefix):
            _record_group_fragment(inner, None, base_offset=match.start(group_name))

    # 5. Standalone prefixed tokens: E\d+, IE\d+, INS \d+
    for regex, default_prefix in (
        (_ENUMBER_RE, "E"),
        (_IENUMBER_RE, "E"),
        (_INS_RE, "INS"),
    ):
        for match in regex.finditer(ingredients_text):
            if _in_alt_span(match.start(), match.end()):
                continue
            raw_token = match.group(1)
            normalized = _normalize_raw_code(raw_token)
            if normalized is None:
                continue
            cleaned, _ = normalized
            resolved = _resolve_code(cleaned)
            if resolved is not None:
                _record_confirmed(resolved, match.group(0).strip(), None)
            else:
                unknown_key = f"UNKNOWN:{cleaned}"
                display = (
                    f"E{cleaned}"
                    if default_prefix == "E"
                    else f"INS {cleaned}"
                )
                _record_confirmed(unknown_key, display, None)

    # 6. Exact unnumbered chemical aliases (e.g., "soya lecithin", "maltitol")
    for key, pattern in _ALIAS_PATTERNS:
        if key not in confirmed and key not in alternatives and pattern.search(ingredients_text):
            confirmed[key] = (key, None)

    # Confirmed occurrence overrides alternative ambiguity for the same key
    for key in list(alternatives):
        if key in confirmed:
            del alternatives[key]

    entries: list[AdditiveEntry] = []
    unknown_codes: list[str] = []
    known_count = 0

    all_items: list[tuple[str, str, str | None, str, str | None]] = [
        (key, raw_display, flabel, "confirmed", None)
        for key, (raw_display, flabel) in confirmed.items()
    ] + [
        (key, raw_display, flabel, "alternative", group_id)
        for key, (raw_display, flabel, group_id) in alternatives.items()
    ]

    for key, raw_display, inferred_func, presence, group_id in all_items:
        if key.startswith("UNKNOWN:"):
            code_display = raw_display
            unknown_codes.append(code_display)
            entries.append(
                AdditiveEntry(
                    ins=code_display,
                    name=f"Unlisted additive ({code_display})",
                    function=inferred_func or "Declared food additive",
                    concern="unknown",
                    note="Unknown additive: no data yet.",
                    why=(
                        "This INS/E code appears on the ingredients list, but is not yet mapped in "
                        "our verified additive database."
                    ),
                    typical_uses=inferred_func or "Check declared functional class on package",
                    source="Declared on pack; not yet in reference database",
                    presence=presence,
                    alternative_group=group_id,
                    raw_code=raw_display,
                )
            )
            continue

        meta = ADDITIVES[key]
        known_count += 1
        entries.append(
            AdditiveEntry(
                ins=key,
                name=meta["name"],
                function=meta["function"],
                concern=meta["concern"],
                note=meta.get("note"),
                why=meta.get("why"),
                typical_uses=meta.get("typical_uses"),
                source=meta.get("source"),
                presence=presence,
                alternative_group=group_id,
                raw_code=raw_display if raw_display != key else None,
            )
        )

    entries.sort(key=lambda e: (_CONCERN_ORDER.get(e.concern, 99), e.ins))

    alt_groups: dict[str, list[str]] = {}
    for entry in entries:
        if entry.presence == "alternative" and entry.alternative_group:
            alt_groups.setdefault(entry.alternative_group, []).append(entry.ins)

    confirmed_count = sum(1 for e in entries if e.presence == "confirmed")
    declared_count = confirmed_count + len(alt_groups)
    detected_count = len(entries)
    has_alternatives = bool(alt_groups)

    notes: list[str] = []
    if unknown_codes:
        codes_str = ", ".join(sorted(set(unknown_codes)))
        notes.append(
            f"Unknown additive codes declared on pack (no safety summary yet): {codes_str}."
        )
    if alt_groups:
        alt_text = "; ".join(" or ".join(codes) for codes in alt_groups.values())
        notes.append(
            f"Pack lists alternative additives ({alt_text}) — "
            "manufacturer does not specify which is inside."
        )

    summary = AdditiveSummary(
        declared_count=declared_count,
        detected_count=detected_count,
        known_count=known_count,
        unknown_codes=sorted(set(unknown_codes)),
        has_alternatives=has_alternatives,
        reconciliation_note=" ".join(notes) if notes else None,
    )
    return AdditiveScanResult(entries=entries, summary=summary)


def detect_additives(ingredients_text: str) -> list[AdditiveEntry]:
    """Backwards-compatible entry point returning sorted AdditiveEntry list."""
    return scan_additives(ingredients_text).entries
