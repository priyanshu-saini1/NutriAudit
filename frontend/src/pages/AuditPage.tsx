import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ChevronDown,
  FileEdit,
  FileText,
  Package,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';

import { AdditivesCard } from '@/components/audit/AdditivesCard';
import { AllergenChip } from '@/components/audit/AllergenChip';
import { BetterAlternativesCard } from '@/components/audit/BetterAlternativesCard';
import { ClaimAuditCard } from '@/components/audit/ClaimAuditCard';
import { NOVABadge } from '@/components/audit/NOVABadge';
import { NutritionProfileCard } from '@/components/audit/NutritionProfileCard';
import { RealitySummaryCard } from '@/components/audit/RealitySummaryCard';
import { SugarAliasAlert } from '@/components/audit/SugarAliasAlert';
import { ManualAuditModal } from '@/components/scanner/ManualAuditModal';
import { useAudit } from '@/hooks/useAudit';
import { ApiError } from '@/lib/api';
import { BARCODE_PATTERN } from '@/lib/constants';
import { saveRecentScan } from '@/lib/recentScans';
import type { AuditResult } from '@/types/audit';

type ManualLocationState = {
  manualAudit?: AuditResult;
} | null;

export function AuditPage() {
  const { barcode = '' } = useParams<{ barcode: string }>();
  const location = useLocation();
  const stateData = (location.state as ManualLocationState)?.manualAudit;

  const isManualRoute = location.pathname === '/audit/manual' || barcode === 'manual';
  const [overrideEntry, setOverrideEntry] = useState<{ key: string; data: AuditResult } | null>(
    null,
  );
  const [manualModalOpen, setManualModalOpen] = useState(false);

  const isValidBarcode = isManualRoute || BARCODE_PATTERN.test(barcode);
  const query = useAudit(isManualRoute ? '' : barcode);
  const manualOverride =
    overrideEntry && overrideEntry.key === `${location.key}:${barcode}`
      ? overrideEntry.data
      : undefined;
  const setManualOverride = (result: AuditResult) => {
    setOverrideEntry({ key: `${location.key}:${barcode}`, data: result });
  };
  const data = manualOverride ?? (isManualRoute ? stateData : query.data);

  useEffect(() => {
    if (data && data.product.barcode !== 'manual') {
      saveRecentScan({
        barcode: data.product.barcode,
        productName: data.product.product_name,
        verdict: data.reality.verdict,
      });
    }
  }, [data]);

  const [ingredientsOpen, setIngredientsOpen] = useState(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true,
  );

  if (isManualRoute && !data) {
    return (
      <div className="my-auto mx-auto w-full max-w-xl rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-6 sm:p-8">
        <h1 className="font-display text-xl font-bold text-[#282B42]">
          Enter Ingredients Manually
        </h1>
        <p className="mt-2 text-base text-[#475063]">
          Copy or type a packet’s ingredients and nutrition facts to check hidden sugars,
          additives, allergens, and ultra-processing.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => setManualModalOpen(true)}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-md bg-[#282B42] px-4 py-2 text-sm font-semibold text-white hover:bg-[#363A59]"
          >
            <FileEdit className="h-4 w-4" aria-hidden="true" />
            Open Ingredient Form
          </button>
          <Link
            to="/"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-md border border-[#D1D5DB] bg-white px-4 py-2 text-sm font-semibold text-[#282B42] hover:bg-[#F3F4F6]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to lookup
          </Link>
        </div>

        <ManualAuditModal
          open={manualModalOpen}
          onClose={() => setManualModalOpen(false)}
          onSuccess={(result) => setManualOverride(result)}
        />
      </div>
    );
  }

  if (!isValidBarcode) {
    return (
      <div className="my-auto mx-auto w-full max-w-xl rounded-md border border-red-200 bg-red-50 p-6 sm:p-8">
        <h1 className="font-display text-xl font-bold text-red-950">Barcode Number Incomplete</h1>
        <p className="mt-2 text-base leading-relaxed text-red-900">
          Barcodes on food packets have 8 to 14 digits (EAN-8, EAN-13, or UPC). Double-check the
          numbers under the barcode, or enter the ingredients directly instead.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            to="/"
            className="inline-flex min-h-[44px] items-center gap-2 rounded-md bg-[#282B42] px-4 py-2 text-sm font-semibold text-white hover:bg-[#363A59]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Try Another Barcode
          </Link>
          <button
            type="button"
            onClick={() => setManualModalOpen(true)}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-md border border-[#D1D5DB] bg-white px-4 py-2 text-sm font-semibold text-[#282B42] hover:bg-[#F8F9FA]"
          >
            <FileEdit className="h-4 w-4" aria-hidden="true" />
            Enter Ingredients Manually
          </button>
        </div>

        <ManualAuditModal
          open={manualModalOpen}
          onClose={() => setManualModalOpen(false)}
          onSuccess={(result) => setManualOverride(result)}
        />
      </div>
    );
  }

  if (!isManualRoute && query.isLoading) {
    return (
      <div aria-busy="true" className="space-y-5">
        <div className="h-24 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
        <div className="h-32 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <div className="h-40 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
            <div className="h-64 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
          </div>
          <div className="space-y-4 lg:col-span-7">
            <div className="h-32 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
            <div className="h-56 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
          </div>
        </div>
      </div>
    );
  }

  if (!data && (query.isError || !isManualRoute)) {
    const apiErr = query.error instanceof ApiError ? query.error : null;
    const isNotFound = apiErr?.status === 404;
    const isMissingData = apiErr?.status === 422;

    const title = isNotFound
      ? 'Product Not Found in Database'
      : isMissingData
        ? 'Pack Ingredients & Nutrition Are Missing'
        : 'Could Not Load This Check';

    const message = isNotFound
      ? `We checked our India catalog and Open Food Facts for barcode ${barcode}, but this packet hasn't been added yet.`
      : isMissingData
        ? 'This barcode exists in Open Food Facts, but neither its ingredients list nor nutrition panel has been filled in yet.'
        : query.error instanceof Error
          ? `Temporary connection issue while checking ${barcode}: ${query.error.message}.`
          : 'Temporary connection issue while loading this barcode check.';

    return (
      <div className="my-auto mx-auto w-full max-w-xl rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-6 sm:p-8">
        <div className="flex items-start gap-3">
          <AlertCircle className="mt-0.5 h-6 w-6 shrink-0 text-[#DC2626]" aria-hidden="true" />
          <div className="space-y-3">
            <h1 className="font-display text-xl font-bold text-[#282B42]">{title}</h1>
            <p className="text-base leading-relaxed text-[#475063]">{message}</p>
            {barcode && (
              <p className="font-mono text-sm text-[#475063]">Barcode: {barcode}</p>
            )}

            <div className="flex flex-col gap-2.5 pt-2 sm:flex-row">
              <button
                type="button"
                onClick={() => setManualModalOpen(true)}
                className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md bg-[#282B42] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#363A59]"
              >
                <FileEdit className="h-4 w-4" aria-hidden="true" />
                Enter Ingredients from Pack
              </button>
              <Link
                to="/"
                className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md border border-[#D1D5DB] bg-white px-4 py-2.5 text-sm font-semibold text-[#282B42] hover:bg-[#F3F4F6]"
              >
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Try Another Barcode
              </Link>
            </div>
          </div>
        </div>

        <ManualAuditModal
          open={manualModalOpen}
          onClose={() => setManualModalOpen(false)}
          initialBarcode={barcode}
          onSuccess={(result) => setManualOverride(result)}
        />
      </div>
    );
  }

  if (!data) return null;

  const {
    product,
    reality,
    nova,
    sugars,
    additives,
    additive_summary,
    allergens,
    may_contain_allergens = [],
    macros,
    portions,
    claims,
    claim_audit_status,
    data_quality,
    better_alternatives = [],
  } = data;

  const hasWarnings = Boolean(data_quality && data_quality.warnings.length > 0);
  const servingLabel = portions?.serving_size_label;
  const packLabel = portions?.package_size_label;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link
          to="/"
          className="inline-flex min-h-[44px] items-center gap-2 rounded-md px-2 text-sm font-semibold text-[#475063] hover:bg-[#F3F4F6] hover:text-[#282B42]"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Check another product
        </Link>

        <button
          type="button"
          onClick={() => setManualModalOpen(true)}
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-md border border-[#D1D5DB] bg-white px-3 py-2 text-xs font-semibold text-[#282B42] hover:border-[#282B42]"
        >
          <FileEdit className="h-3.5 w-3.5" aria-hidden="true" />
          Edit / Test Custom Ingredients
        </button>
      </div>

      {/* Product Header */}
      <header className="flex flex-col justify-between gap-4 rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-4 sm:flex-row sm:items-center">
        <div className="flex items-start gap-4">
          {product.image_url ? (
            <img
              src={product.image_url}
              alt={product.product_name}
              className="h-16 w-16 shrink-0 rounded border border-[#E5E7EB] bg-white object-contain p-1"
            />
          ) : (
            <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded border border-[#E5E7EB] bg-white text-[#6B7280]">
              <Package className="h-6 w-6" aria-hidden="true" />
            </div>
          )}
          <div>
            <h1 className="font-display text-xl font-bold leading-snug text-[#282B42] sm:text-2xl">
              {product.product_name}
            </h1>
            <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-[#475063]">
              {product.brands && (
                <span className="font-semibold text-[#282B42]">{product.brands}</span>
              )}
              {product.barcode !== 'manual' && (
                <span className="font-mono text-xs tabular-nums">{product.barcode}</span>
              )}
              {servingLabel && <span>Serving: {servingLabel}</span>}
              {packLabel && <span>Pack: {packLabel}</span>}
            </div>
          </div>
        </div>
      </header>

      {/* Partial data or crowd-sourced anomaly notice */}
      {hasWarnings && data_quality && (
        <aside
          aria-label="Data quality warnings"
          className="flex flex-col justify-between gap-3 rounded-md border border-amber-300 bg-amber-50 p-4 sm:flex-row sm:items-center"
        >
          <div className="flex items-start gap-2.5 text-sm text-amber-950">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#B45309]" aria-hidden="true" />
            <div>
              <p className="font-bold">
                {data_quality.is_partial ? 'Partial Label Data' : 'Check Against Physical Pack'}
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-sm text-amber-900">
                {data_quality.warnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setManualModalOpen(true)}
            className="inline-flex min-h-[44px] shrink-0 items-center justify-center gap-1.5 rounded-md border border-amber-400 bg-white px-3.5 py-2 text-xs font-bold text-[#282B42] hover:bg-amber-100/50"
          >
            <FileEdit className="h-3.5 w-3.5" aria-hidden="true" />
            Fill Missing Info
          </button>
        </aside>
      )}

      {/* Top Plain-English Verdict & Summary */}
      <RealitySummaryCard reality={reality} portions={portions} />

      {/* Main 2-column audit grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left column: NOVA + Portions & Nutrition Profile + Collapsible Ingredient List */}
        <div className="space-y-5 lg:col-span-5">
          <NOVABadge nova={nova} confidenceTier={data_quality?.confidence_tier} />

          <NutritionProfileCard macros={macros} reality={reality} portions={portions} />

          {/* Progressive disclosure for dense raw ingredient text on mobile */}
          <section className="rounded-md border border-[#E5E7EB] bg-[#F8F9FA]">
            <button
              type="button"
              aria-expanded={ingredientsOpen}
              onClick={() => setIngredientsOpen((prev) => !prev)}
              className="flex min-h-[44px] w-full items-center justify-between gap-2 px-4 py-3 text-left"
            >
              <span className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-[#475063]">
                <FileText className="h-4 w-4" aria-hidden="true" />
                Full Declared Ingredient List
              </span>
              <ChevronDown
                className={`h-4 w-4 text-[#475063] transition-transform ${
                  ingredientsOpen ? 'rotate-180' : ''
                }`}
                aria-hidden="true"
              />
            </button>
            {ingredientsOpen && (
              <div className="border-t border-[#E5E7EB] px-4 py-3">
                <p className="text-base leading-relaxed text-[#282B42] sm:text-sm">
                  {product.ingredients_text || 'Ingredient list not provided on this record.'}
                </p>
              </div>
            )}
          </section>
        </div>

        {/* Right column: Claim Audit + Sugars + Additives + Allergens */}
        <div className="space-y-5 lg:col-span-7">
          <ClaimAuditCard claims={claims} status={claim_audit_status} />

          <SugarAliasAlert
            sugars={sugars}
            unitBasis={reality.unit_basis}
            sugarSeverity={reality.sugar_severity}
            portions={portions}
          />

          <AdditivesCard additives={additives} summary={additive_summary} />

          {/* Allergens: Confirmed vs May Contain traces */}
          {allergens.length === 0 && may_contain_allergens.length === 0 ? (
            <section className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-[#E5E7EB] bg-[#F8F9FA] px-4 py-3 text-sm">
              <h2 className="font-bold uppercase tracking-wider text-[#475063]">
                Major Food Allergens (EU 14 + FSSAI)
              </h2>
              <span className="inline-flex items-center gap-1.5 font-semibold text-[#15803D]">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                None flagged
              </span>
            </section>
          ) : (
            <section
              aria-label="Food allergens and trace warnings"
              className="space-y-3 rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-bold uppercase tracking-wider text-[#475063]">
                  Major Food Allergens (EU 14 + FSSAI)
                </h2>
                <span className="font-mono text-xs font-semibold tabular-nums text-[#B45309]">
                  {allergens.length} confirmed
                  {may_contain_allergens.length > 0
                    ? ` · ${may_contain_allergens.length} possible trace`
                    : ''}
                </span>
              </div>

              {allergens.length > 0 && (
                <div>
                  <p className="mb-1.5 text-xs font-bold uppercase tracking-wide text-[#475063]">
                    Contains:
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {allergens.map((allergen) => (
                      <AllergenChip key={allergen} allergen={allergen} present variant="confirmed" />
                    ))}
                  </div>
                </div>
              )}

              {may_contain_allergens.length > 0 && (
                <div className="border-t border-[#E5E7EB] pt-2.5">
                  <p className="mb-1.5 text-xs font-bold uppercase tracking-wide text-[#475063]">
                    May contain traces (shared facility / equipment warning):
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {may_contain_allergens.map((allergen) => (
                      <AllergenChip
                        key={`trace-${allergen}`}
                        allergen={allergen}
                        present
                        variant="may_contain"
                      />
                    ))}
                  </div>
                </div>
              )}
            </section>
          )}
        </div>
      </div>

      {/* Category Alternatives (only displayed when >=2 cleaner local matches exist) */}
      <BetterAlternativesCard alternatives={better_alternatives} />

      <ManualAuditModal
        open={manualModalOpen}
        onClose={() => setManualModalOpen(false)}
        initialBarcode={product.barcode !== 'manual' ? product.barcode : undefined}
        initialProductName={product.product_name}
        initialIngredients={product.ingredients_text ?? ''}
        onSuccess={(result) => setManualOverride(result)}
      />
    </div>
  );
}
