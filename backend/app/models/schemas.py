"""Pydantic v2 request/response schemas for NutriAudit API v1."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# ── Shared ────────────────────────────────────────────────────────────────────


class ProductStub(BaseModel):
    """Base product identity fields."""

    model_config = ConfigDict(from_attributes=True)

    barcode: str
    product_name: str
    brands: str | None = None
    image_url: str | None = None
    nova_group: int | None = None
    source: str = "seed"


class ProductDetail(ProductStub):
    """Full product record including ingredients and nutriments."""

    ingredients_text: str | None = None
    category_tag: str | None = None
    nutriments: dict[str, Any] = Field(default_factory=dict)
    allergens_tags: list[str] = Field(default_factory=list)
    labels_tags: list[str] = Field(default_factory=list)
    serving_size: str | None = None
    serving_quantity: float | None = None
    package_quantity: str | None = None
    package_quantity_g: float | None = None


# ── Audit ─────────────────────────────────────────────────────────────────────


class NOVAResult(BaseModel):
    group: int = Field(ge=1, le=4)
    label: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)


class SugarSource(BaseModel):
    term: str
    kind: Literal["plain", "alias"] = "alias"


class SugarResult(BaseModel):
    total_g: float | None = None
    aliases_found: list[str] = Field(default_factory=list)
    plain_sugars: list[str] = Field(default_factory=list)
    sources_found: list[SugarSource] = Field(default_factory=list)


class AdditiveEntry(BaseModel):
    ins: str
    name: str
    function: str
    concern: str  # none | low | medium | high | unknown
    note: str | None = None
    why: str | None = None
    typical_uses: str | None = None
    source: str | None = None
    presence: str = "confirmed"  # confirmed | alternative
    alternative_group: str | None = None
    raw_code: str | None = None


class AdditiveSummary(BaseModel):
    declared_count: int = 0
    detected_count: int = 0
    known_count: int = 0
    unknown_codes: list[str] = Field(default_factory=list)
    has_alternatives: bool = False
    reconciliation_note: str | None = None


class ClaimResult(BaseModel):
    claim: str
    verdict: str  # TRUE | FALSE | UNVERIFIABLE
    reason: str


class MacroProfile(BaseModel):
    energy_kcal: float | None = None
    fat_g: float | None = None
    saturated_fat_g: float | None = None
    carbs_g: float | None = None
    sugars_g: float | None = None
    fiber_g: float | None = None
    proteins_g: float | None = None
    salt_g: float | None = None
    sodium_mg: float | None = None
    sodium_is_estimated: bool = False


class PortionProfile(BaseModel):
    label: str
    amount_g_or_ml: float | None = None
    energy_kcal: float | None = None
    fat_g: float | None = None
    saturated_fat_g: float | None = None
    carbs_g: float | None = None
    sugars_g: float | None = None
    fiber_g: float | None = None
    proteins_g: float | None = None
    salt_g: float | None = None
    sodium_mg: float | None = None
    sugar_teaspoons: float | None = None
    estimated_from_100g: bool = False


class NutritionPortions(BaseModel):
    per_100: PortionProfile
    per_serving: PortionProfile | None = None
    per_pack: PortionProfile | None = None
    serving_size_label: str | None = None
    serving_source: str = "unknown"  # product_label | calculated_from_100g | unknown
    package_size_label: str | None = None


class VerdictFactor(BaseModel):
    label: str
    observed: str
    threshold: str
    severity: str  # high | medium | low | positive | info
    impact: str
    source: str


class DataQualityInfo(BaseModel):
    confidence_tier: Literal["high", "medium", "low"] = "high"
    confidence_score: float = Field(ge=0.0, le=1.0, default=1.0)
    reason: str = ""
    has_ingredients: bool = True
    has_nutrition: bool = True
    warnings: list[str] = Field(default_factory=list)
    is_partial: bool = False


class AlternativeProduct(BaseModel):
    barcode: str
    product_name: str
    brands: str | None = None
    verdict: str
    verdict_label: str
    nova_group: int | None = None
    sugars_g: float | None = None
    reason: str


class RealitySummary(BaseModel):
    verdict: str  # avoid | limit | clean
    verdict_label: str
    verdict_reason: str
    plain_summary: str = ""
    frequency_guidance: str = ""
    verdict_breakdown: list[VerdictFactor] = Field(default_factory=list)
    is_beverage: bool = False
    unit_basis: str = "100g"  # 100ml | 100g
    sugar_teaspoons: float | None = None
    sugar_severity: str = "none"  # none | medium | high
    fat_severity: str = "none"
    sat_fat_severity: str = "none"
    sodium_severity: str = "none"
    top_ingredients: list[str] = Field(default_factory=list)
    veg_status: str = "veg"  # veg | non_veg | ambiguous
    veg_note: str | None = None
    category_context: str = "general"  # general | infant_formula | supplement | culinary_ingredient
    category_note: str | None = None
    positive_notes: list[str] = Field(default_factory=list)


class AuditResult(BaseModel):
    schema_version: int = 5
    product: ProductDetail
    reality: RealitySummary
    nova: NOVAResult
    sugars: SugarResult
    additives: list[AdditiveEntry] = Field(default_factory=list)
    additive_summary: AdditiveSummary = Field(default_factory=AdditiveSummary)
    allergens: list[str] = Field(default_factory=list)
    may_contain_allergens: list[str] = Field(default_factory=list)
    macros: MacroProfile
    portions: NutritionPortions | None = None
    claims: list[ClaimResult] = Field(default_factory=list)
    claim_audit_status: Literal["checked", "none_detected", "unavailable"] = "none_detected"
    data_quality: DataQualityInfo = Field(default_factory=DataQualityInfo)
    better_alternatives: list[AlternativeProduct] = Field(default_factory=list)
    audit_confidence: float = Field(ge=0.0, le=1.0, default=1.0)


# ── Request bodies ────────────────────────────────────────────────────────────


class AuditRequest(BaseModel):
    barcode: str = Field(
        pattern=r"^\d{8,14}$",
        description="EAN-13/EAN-8/UPC barcode digits",
    )


class ManualAuditRequest(BaseModel):
    product_name: str = Field(default="Custom Product", min_length=1, max_length=160)
    brands: str | None = Field(default=None, max_length=120)
    ingredients_text: str | None = Field(default=None, max_length=4000)
    is_beverage: bool | None = None
    serving_size: str | None = Field(default=None, max_length=80)
    energy_kcal: float | None = Field(default=None, ge=0, le=2000)
    fat_g: float | None = Field(default=None, ge=0, le=100)
    saturated_fat_g: float | None = Field(default=None, ge=0, le=100)
    carbs_g: float | None = Field(default=None, ge=0, le=100)
    sugars_g: float | None = Field(default=None, ge=0, le=100)
    fiber_g: float | None = Field(default=None, ge=0, le=100)
    proteins_g: float | None = Field(default=None, ge=0, le=100)
    salt_g: float | None = Field(default=None, ge=0, le=100)
    sodium_mg: float | None = Field(default=None, ge=0, le=40000)


# ── Health ────────────────────────────────────────────────────────────────────


class HealthResponse(BaseModel):
    status: str
    ram_mb: float
    database: str
    version: str = "1.0.0"
