export type NOVAGroup = 1 | 2 | 3 | 4;
export type ConcernLevel = 'none' | 'low' | 'medium' | 'high' | 'unknown';
export type SeverityLevel = 'none' | 'medium' | 'high';
export type ClaimVerdict = 'TRUE' | 'FALSE' | 'UNVERIFIABLE';
export type VerdictType = 'avoid' | 'limit' | 'clean';
export type VegStatus = 'veg' | 'non_veg' | 'ambiguous';
export type ClaimAuditStatus = 'checked' | 'none_detected' | 'unavailable';
export type ConfidenceTier = 'high' | 'medium' | 'low';
export type CategoryContext =
  | 'general'
  | 'infant_formula'
  | 'supplement'
  | 'culinary_ingredient';

export interface ProductStub {
  barcode: string;
  product_name: string;
  brands: string | null;
  image_url: string | null;
  nova_group: number | null;
  source: string;
}

export interface ProductDetail extends ProductStub {
  ingredients_text: string | null;
  category_tag: string | null;
  nutriments: Record<string, number | undefined>;
  allergens_tags: string[];
  labels_tags: string[];
  serving_size?: string | null;
  serving_quantity?: number | null;
  package_quantity?: string | null;
  package_quantity_g?: number | null;
}

export interface NOVAResult {
  group: NOVAGroup;
  label: string;
  evidence: string[];
  confidence: number;
}

export interface SugarSource {
  term: string;
  kind: 'plain' | 'alias';
}

export interface SugarResult {
  total_g: number | null;
  aliases_found: string[];
  plain_sugars?: string[];
  sources_found?: SugarSource[];
}

export interface AdditiveEntry {
  ins: string;
  name: string;
  function: string;
  concern: ConcernLevel;
  note: string | null;
  why?: string | null;
  typical_uses?: string | null;
  source?: string | null;
  presence?: 'confirmed' | 'alternative' | string;
  alternative_group?: string | null;
  raw_code?: string | null;
}

export interface AdditiveSummary {
  declared_count: number;
  detected_count: number;
  known_count: number;
  unknown_codes: string[];
  has_alternatives: boolean;
  reconciliation_note: string | null;
}

export interface ClaimResult {
  claim: string;
  verdict: ClaimVerdict;
  reason: string;
}

export interface MacroProfile {
  energy_kcal: number | null;
  fat_g: number | null;
  saturated_fat_g: number | null;
  carbs_g: number | null;
  sugars_g: number | null;
  fiber_g: number | null;
  proteins_g: number | null;
  salt_g: number | null;
  sodium_mg: number | null;
  sodium_is_estimated?: boolean;
}

export interface PortionProfile {
  label: string;
  amount_g_or_ml: number | null;
  energy_kcal: number | null;
  fat_g: number | null;
  saturated_fat_g: number | null;
  carbs_g: number | null;
  sugars_g: number | null;
  fiber_g: number | null;
  proteins_g: number | null;
  salt_g: number | null;
  sodium_mg: number | null;
  sugar_teaspoons: number | null;
  estimated_from_100g: boolean;
}

export interface NutritionPortions {
  per_100: PortionProfile;
  per_serving: PortionProfile | null;
  per_pack: PortionProfile | null;
  serving_size_label: string | null;
  serving_source: 'product_label' | 'calculated_from_100g' | 'unknown' | string;
  package_size_label: string | null;
}

export interface VerdictFactor {
  label: string;
  observed: string;
  threshold: string;
  severity: 'high' | 'medium' | 'low' | 'positive' | 'info' | string;
  impact: string;
  source: string;
}

export interface DataQualityInfo {
  confidence_tier: ConfidenceTier;
  confidence_score: number;
  reason: string;
  has_ingredients: boolean;
  has_nutrition: boolean;
  warnings: string[];
  is_partial: boolean;
}

export interface AlternativeProduct {
  barcode: string;
  product_name: string;
  brands: string | null;
  verdict: string;
  verdict_label: string;
  nova_group: number | null;
  sugars_g: number | null;
  reason: string;
}

export interface RealitySummary {
  verdict: VerdictType;
  verdict_label: string;
  verdict_reason: string;
  plain_summary?: string;
  frequency_guidance?: string;
  verdict_breakdown?: VerdictFactor[];
  is_beverage: boolean;
  unit_basis: '100ml' | '100g';
  sugar_teaspoons: number | null;
  sugar_severity: SeverityLevel;
  fat_severity: SeverityLevel;
  sat_fat_severity: SeverityLevel;
  sodium_severity: SeverityLevel;
  top_ingredients: string[];
  veg_status: VegStatus;
  veg_note: string | null;
  category_context?: CategoryContext;
  category_note?: string | null;
  positive_notes?: string[];
}

export interface AuditResult {
  schema_version: number;
  product: ProductDetail;
  reality: RealitySummary;
  nova: NOVAResult;
  sugars: SugarResult;
  additives: AdditiveEntry[];
  additive_summary?: AdditiveSummary;
  allergens: string[];
  may_contain_allergens?: string[];
  macros: MacroProfile;
  portions?: NutritionPortions | null;
  claims: ClaimResult[];
  claim_audit_status?: ClaimAuditStatus;
  data_quality?: DataQualityInfo;
  better_alternatives?: AlternativeProduct[];
  audit_confidence: number;
}

export interface ManualAuditPayload {
  product_name: string;
  brands?: string | null;
  ingredients_text?: string | null;
  is_beverage?: boolean | null;
  serving_size?: string | null;
  energy_kcal?: number | null;
  fat_g?: number | null;
  saturated_fat_g?: number | null;
  carbs_g?: number | null;
  sugars_g?: number | null;
  fiber_g?: number | null;
  proteins_g?: number | null;
  salt_g?: number | null;
  sodium_mg?: number | null;
}

export interface HealthResponse {
  status: string;
  ram_mb: number;
  database: string;
  version: string;
}
