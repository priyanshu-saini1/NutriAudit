"""Pydantic v2 request/response schemas for NutriAudit API v1."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# ── Shared ────────────────────────────────────────────────────────────────────


class ProductStub(BaseModel):
    """Minimal product info returned in search results."""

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


# ── Search ────────────────────────────────────────────────────────────────────


class SearchResponse(BaseModel):
    results: list[ProductStub]
    total: int
    page: int
    from_cache: bool
    live_fallback_used: bool = False


# ── Audit ─────────────────────────────────────────────────────────────────────


class NOVAResult(BaseModel):
    group: int = Field(ge=1, le=4)
    label: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)


class SugarResult(BaseModel):
    total_g: float | None = None
    aliases_found: list[str] = Field(default_factory=list)


class AdditiveEntry(BaseModel):
    ins: str
    name: str
    function: str
    concern: str  # none | low | medium | high
    note: str | None = None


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


class RealitySummary(BaseModel):
    verdict: str  # avoid | limit | clean
    verdict_label: str
    verdict_reason: str
    is_beverage: bool = False
    unit_basis: str = "100g"  # 100ml | 100g
    sugar_teaspoons: float | None = None
    sugar_severity: str = "none"  # none | medium | high
    fat_severity: str = "none"
    sat_fat_severity: str = "none"
    sodium_severity: str = "none"
    top_ingredients: list[str] = Field(default_factory=list)
    veg_status: str = "veg"  # veg | non_veg
    veg_note: str | None = None


class AuditResult(BaseModel):
    schema_version: int = 3
    product: ProductDetail
    reality: RealitySummary
    nova: NOVAResult
    sugars: SugarResult
    additives: list[AdditiveEntry] = Field(default_factory=list)
    allergens: list[str] = Field(default_factory=list)
    macros: MacroProfile
    claims: list[ClaimResult] = Field(default_factory=list)
    audit_confidence: float = Field(ge=0.0, le=1.0, default=1.0)


# ── Request bodies ────────────────────────────────────────────────────────────


class AuditRequest(BaseModel):
    barcode: str = Field(
        pattern=r"^\d{8,14}$",
        description="EAN-13/EAN-8/UPC barcode digits",
    )


# ── Health ────────────────────────────────────────────────────────────────────


class HealthResponse(BaseModel):
    status: str
    ram_mb: float
    database: str
    version: str = "1.0.0"
