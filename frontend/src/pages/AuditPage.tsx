import { AlertCircle, ArrowLeft, CheckCircle2, FileText, Package } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';

import { AdditiveRow } from '@/components/audit/AdditiveRow';
import { AllergenChip } from '@/components/audit/AllergenChip';
import { ClaimFlag } from '@/components/audit/ClaimFlag';
import { NOVABadge } from '@/components/audit/NOVABadge';
import { NutrientBar } from '@/components/audit/NutrientBar';
import { RealitySummaryCard } from '@/components/audit/RealitySummaryCard';
import { SugarAliasAlert } from '@/components/audit/SugarAliasAlert';
import { useAudit } from '@/hooks/useAudit';
import { ApiError } from '@/lib/api';
import { BARCODE_PATTERN, RDA_2000_KCAL } from '@/lib/constants';

export function AuditPage() {
  const { barcode = '' } = useParams<{ barcode: string }>();
  const isValidBarcode = BARCODE_PATTERN.test(barcode);
  const { data, isLoading, isError, error } = useAudit(barcode);

  if (!isValidBarcode) {
    return (
      <div className="my-auto mx-auto w-full max-w-xl rounded-md border border-red-200 bg-red-50 p-6 sm:p-8">
        <h1 className="font-display text-lg font-bold text-red-900">Invalid Barcode Format</h1>
        <p className="mt-1.5 text-xs leading-relaxed text-red-800">
          Barcodes must contain 8 to 14 numeric digits (EAN-8, EAN-13, or UPC).
        </p>
        <Link
          to="/"
          className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#282B42] underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to lookup
        </Link>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div aria-busy="true" className="space-y-5">
        <div className="h-24 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
        <div className="h-24 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <div className="h-36 animate-pulse rounded-md border border-[#E5E7EB] bg-[#F8F9FA]" />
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

  if (isError || !data) {
    const apiErr = error instanceof ApiError ? error : null;
    const message =
      apiErr?.status === 404
        ? `Barcode ${barcode} was not found in Open Food Facts or the India catalog.`
        : apiErr?.status === 422
          ? 'This product record exists in Open Food Facts, but its ingredient list is missing so a clinical audit cannot be completed.'
          : error instanceof Error
            ? error.message
            : 'Could not complete product audit.';

    return (
      <div className="my-auto mx-auto w-full max-w-xl rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-6 sm:p-8">
        <div className="flex items-start gap-3">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#EF4444]" aria-hidden="true" />
          <div>
            <h1 className="font-display text-lg font-bold text-[#282B42]">Audit Cannot Be Completed</h1>
            <p className="mt-1.5 text-sm text-[#525B6B]">{message}</p>
            <p className="mt-2 font-mono text-xs text-[#6B7280]">Barcode: {barcode}</p>
            <Link
              to="/"
              className="mt-4 inline-flex items-center gap-1.5 rounded-md bg-[#282B42] px-4 py-2 text-xs font-medium text-white hover:bg-[#363A59]"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Scan or Enter Another Barcode
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const { product, reality, nova, sugars, additives, allergens, macros, claims } = data;

  return (
    <div className="space-y-5">
      <div>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#525B6B] hover:text-[#282B42]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          New product audit
        </Link>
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
            <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded border border-[#E5E7EB] bg-white text-[#9CA3AF]">
              <Package className="h-6 w-6" aria-hidden="true" />
            </div>
          )}
          <div>
            <h1 className="font-display text-lg font-bold leading-snug text-[#282B42] sm:text-xl">
              {product.product_name}
            </h1>
            <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#525B6B]">
              {product.brands && (
                <span className="font-semibold text-[#282B42]">{product.brands}</span>
              )}
              <span className="font-mono tabular-nums">{product.barcode}</span>
            </div>
          </div>
        </div>
      </header>

      {/* Top Reality Summary Card */}
      <RealitySummaryCard reality={reality} />

      {/* Main 2-column audit grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left column: NOVA + Nutrition Profile (unified colors + 100ml/100g) + Ingredients */}
        <div className="space-y-5 lg:col-span-5">
          <NOVABadge nova={nova} />

          <section className="space-y-4 rounded-md border border-[#E5E7EB] bg-white p-4">
            <div className="flex items-baseline justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
                Nutrition Profile (per {reality.unit_basis})
              </h3>
              <span className="font-mono text-[11px] text-[#525B6B]">% of 2000 kcal RDA</span>
            </div>

            <div className="space-y-3">
              <NutrientBar
                label="Energy"
                value={macros.energy_kcal}
                unit="kcal"
                rdaReference={RDA_2000_KCAL.energy_kcal}
              />
              <NutrientBar
                label="Total Fat"
                value={macros.fat_g}
                unit="g"
                rdaReference={RDA_2000_KCAL.fat_g}
                concern={reality.fat_severity}
              />
              <NutrientBar
                label="Saturated Fat"
                value={macros.saturated_fat_g}
                unit="g"
                rdaReference={RDA_2000_KCAL.saturated_fat_g}
                concern={reality.sat_fat_severity}
              />
              <NutrientBar
                label="Total Sugars"
                value={macros.sugars_g}
                unit="g"
                rdaReference={RDA_2000_KCAL.sugars_g}
                concern={reality.sugar_severity}
              />
              <NutrientBar
                label="Dietary Fiber"
                value={macros.fiber_g}
                unit="g"
                rdaReference={RDA_2000_KCAL.fiber_g}
              />
              <NutrientBar
                label="Protein"
                value={macros.proteins_g}
                unit="g"
                rdaReference={RDA_2000_KCAL.proteins_g}
              />
              <NutrientBar
                label="Sodium (derived)"
                value={macros.sodium_mg}
                unit="mg"
                rdaReference={RDA_2000_KCAL.sodium_mg}
                concern={reality.sodium_severity}
              />
            </div>
          </section>

          <section className="rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-4">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-[#525B6B]" aria-hidden="true" />
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
                Declared Ingredient List
              </h3>
            </div>
            <p className="mt-2.5 text-xs leading-relaxed text-[#282B42]">
              {product.ingredients_text}
            </p>
          </section>
        </div>

        {/* Right column: Conditional Claims + Sugars + Additives + Compact Allergens */}
        <div className="space-y-5 lg:col-span-7">
          {claims.length > 0 && (
            <section className="rounded-md border border-[#E5E7EB] bg-white p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
                Front-of-Pack Claim Audit
              </h3>
              <div className="mt-3 space-y-2.5">
                {claims.map((claim) => (
                  <ClaimFlag key={claim.claim} item={claim} />
                ))}
              </div>
            </section>
          )}

          <SugarAliasAlert
            sugars={sugars}
            unitBasis={reality.unit_basis}
            sugarSeverity={reality.sugar_severity}
          />

          <section className="rounded-md border border-[#E5E7EB] bg-white p-4">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
                INS &amp; E-Number Chemical Additives
              </h3>
              <span className="font-mono text-xs font-semibold tabular-nums text-[#282B42]">
                {additives.length} detected
              </span>
            </div>

            {additives.length > 0 ? (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-left">
                  <thead>
                    <tr className="text-[11px] font-semibold uppercase tracking-wide text-[#6B7280]">
                      <th className="pb-2 pr-3">Code</th>
                      <th className="pb-2 pr-3">Additive &amp; Function</th>
                      <th className="pb-2 text-right">Assessment</th>
                    </tr>
                  </thead>
                  <tbody>
                    {additives.map((entry) => (
                      <AdditiveRow key={entry.ins} additive={entry} />
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="mt-2.5 text-xs text-[#525B6B]">
                No regulated INS or E-number chemical additives matched in the declared ingredient
                list.
              </p>
            )}
          </section>

          {/* Allergens: 1-line collapsed strip when 0 flagged; only flagged chips when > 0 */}
          {allergens.length === 0 ? (
            <section className="flex items-center justify-between rounded-md border border-[#E5E7EB] bg-[#F8F9FA] px-4 py-2.5 text-xs">
              <h3 className="font-bold uppercase tracking-wider text-[#525B6B]">
                Major Food Allergens (EU 14 + FSSAI)
              </h3>
              <span className="inline-flex items-center gap-1.5 font-medium text-[#15803D]">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                None flagged
              </span>
            </section>
          ) : (
            <section className="rounded-md border border-[#E5E7EB] bg-white p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
                  Major Food Allergens (EU 14 + FSSAI)
                </h3>
                <span className="font-mono text-xs font-semibold tabular-nums text-[#B45309]">
                  {allergens.length} flagged
                </span>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {allergens.map((allergen) => (
                  <AllergenChip key={allergen} allergen={allergen} present />
                ))}
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
