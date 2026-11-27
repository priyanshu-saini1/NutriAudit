export type NOVAGroup = 1 | 2 | 3 | 4;
export type ConcernLevel = 'none' | 'low' | 'medium' | 'high';
export type SeverityLevel = 'none' | 'medium' | 'high';
export type ClaimVerdict = 'TRUE' | 'FALSE' | 'UNVERIFIABLE';
export type VerdictType = 'avoid' | 'limit' | 'clean';
export type VegStatus = 'veg' | 'non_veg';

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
}

export interface SearchResponse {
  results: ProductStub[];
  total: number;
  page: number;
  from_cache: boolean;
  live_fallback_used: boolean;
}

export interface NOVAResult {
  group: NOVAGroup;
  label: string;
  evidence: string[];
  confidence: number;
}

export interface SugarResult {
  total_g: number | null;
  aliases_found: string[];
}

export interface AdditiveEntry {
  ins: string;
  name: string;
  function: string;
  concern: ConcernLevel;
  note: string | null;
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
}

export interface RealitySummary {
  verdict: VerdictType;
  verdict_label: string;
  verdict_reason: string;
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
}

export interface AuditResult {
  schema_version: number;
  product: ProductDetail;
  reality: RealitySummary;
  nova: NOVAResult;
  sugars: SugarResult;
  additives: AdditiveEntry[];
  allergens: string[];
  macros: MacroProfile;
  claims: ClaimResult[];
  audit_confidence: number;
}

export interface HealthResponse {
  status: string;
  ram_mb: number;
  database: string;
  version: string;
}
