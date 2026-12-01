import { AlertTriangle, CheckCircle2, HelpCircle, Info } from 'lucide-react';
import { useState } from 'react';

import { NutrientBar } from '@/components/audit/NutrientBar';
import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import { RDA_2000_KCAL } from '@/lib/constants';
import type { MacroProfile, NutritionPortions, RealitySummary } from '@/types/audit';

type PortionTab = 'per_100' | 'per_serving' | 'per_pack';

type NutritionProfileCardProps = {
  macros: MacroProfile;
  reality: RealitySummary;
  portions?: NutritionPortions | null;
};

export function NutritionProfileCard({ macros, reality, portions }: NutritionProfileCardProps) {
  const [selectedPortion, setSelectedPortion] = useState<PortionTab>('per_100');

  const activeProfile =
    selectedPortion === 'per_serving' && portions?.per_serving
      ? portions.per_serving
      : selectedPortion === 'per_pack' && portions?.per_pack
        ? portions.per_pack
        : portions?.per_100;

  const displayEnergy = activeProfile ? activeProfile.energy_kcal : macros.energy_kcal;
  const displayFat = activeProfile ? activeProfile.fat_g : macros.fat_g;
  const displaySatFat = activeProfile ? activeProfile.saturated_fat_g : macros.saturated_fat_g;
  const displaySugars = activeProfile ? activeProfile.sugars_g : macros.sugars_g;
  const displayFiber = activeProfile ? activeProfile.fiber_g : macros.fiber_g;
  const displayProtein = activeProfile ? activeProfile.proteins_g : macros.proteins_g;
  const displaySodium = activeProfile ? activeProfile.sodium_mg : macros.sodium_mg;

  // Traffic-light severity rules always come from standardized 100g/100ml thresholds
  const showingScaled = selectedPortion !== 'per_100';

  return (
    <section
      aria-label="Nutrition facts and portions"
      className="space-y-4 rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#475063]">
            Nutrition Profile ({activeProfile?.label ?? `per ${reality.unit_basis}`})
          </h2>
        </div>

        <div className="flex items-center gap-0.5 text-xs font-medium text-[#475063]">
          <span>% Daily Value (2000 kcal)</span>
          <GlossaryTooltip termKey="rda" />
        </div>
      </div>

      {/* Portion Switcher */}
      <div className="space-y-2">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Switch nutrition portion size">
          <button
            type="button"
            onClick={() => setSelectedPortion('per_100')}
            aria-pressed={selectedPortion === 'per_100'}
            className={`min-h-[44px] rounded-md border px-3 py-2 text-sm font-semibold transition-colors ${
              selectedPortion === 'per_100'
                ? 'border-[#282B42] bg-[#282B42] text-white'
                : 'border-[#D1D5DB] bg-[#F8F9FA] text-[#282B42] hover:border-[#282B42]'
            }`}
          >
            Per {reality.unit_basis}
          </button>

          {portions?.per_serving ? (
            <button
              type="button"
              onClick={() => setSelectedPortion('per_serving')}
              aria-pressed={selectedPortion === 'per_serving'}
              className={`min-h-[44px] rounded-md border px-3 py-2 text-sm font-semibold transition-colors ${
                selectedPortion === 'per_serving'
                  ? 'border-[#282B42] bg-[#282B42] text-white'
                  : 'border-[#D1D5DB] bg-[#F8F9FA] text-[#282B42] hover:border-[#282B42]'
              }`}
            >
              {portions.per_serving.label}
            </button>
          ) : (
            <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-md border border-dashed border-[#D1D5DB] bg-[#F8F9FA] px-3 py-2 text-xs font-medium text-[#475063]">
              <HelpCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {portions?.serving_size_label
                ? `Serving: ${portions.serving_size_label} (weight unknown)`
                : 'Serving size unknown'}
            </span>
          )}

          {portions?.per_pack && (
            <button
              type="button"
              onClick={() => setSelectedPortion('per_pack')}
              aria-pressed={selectedPortion === 'per_pack'}
              className={`min-h-[44px] rounded-md border px-3 py-2 text-sm font-semibold transition-colors ${
                selectedPortion === 'per_pack'
                  ? 'border-[#282B42] bg-[#282B42] text-white'
                  : 'border-[#D1D5DB] bg-[#F8F9FA] text-[#282B42] hover:border-[#282B42]'
              }`}
            >
              {portions.per_pack.label}
            </button>
          )}
        </div>

        {showingScaled && activeProfile?.estimated_from_100g && (
          <p className="text-xs text-[#475063]">
            Calculated by scaling the per-{reality.unit_basis} nutrition panel to{' '}
            <strong>{activeProfile.label.toLowerCase()}</strong>. Traffic-light tags still reflect
            per-{reality.unit_basis} concentration.
          </p>
        )}
      </div>

      {/* Color & Icon Legend */}
      <div
        aria-label="Bar color legend"
        className="flex flex-wrap items-center gap-x-4 gap-y-1.5 rounded border border-[#E5E7EB] bg-[#F8F9FA] px-3 py-2 text-xs text-[#475063]"
      >
        <span className="inline-flex items-center gap-1 font-medium text-emerald-900">
          <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" aria-hidden="true" />
          Low / Good
        </span>
        <span className="inline-flex items-center gap-1 font-medium text-amber-900">
          <Info className="h-3.5 w-3.5 text-[#D97706]" aria-hidden="true" />
          Moderate
        </span>
        <span className="inline-flex items-center gap-1 font-medium text-red-900">
          <AlertTriangle className="h-3.5 w-3.5 text-[#DC2626]" aria-hidden="true" />
          High (limit)
        </span>
        <span className="inline-flex items-center gap-1 font-medium text-slate-700">
          <span className="h-2.5 w-2.5 rounded-full bg-[#64748B]" aria-hidden="true" />
          Calories (depends on meal)
        </span>
      </div>

      <div className="space-y-3.5">
        <NutrientBar
          label="Energy"
          value={displayEnergy ?? null}
          unit="kcal"
          rdaReference={RDA_2000_KCAL.energy_kcal}
          polarity="neutral"
        />
        <NutrientBar
          label="Total Fat"
          value={displayFat ?? null}
          unit="g"
          rdaReference={RDA_2000_KCAL.fat_g}
          concern={reality.fat_severity}
          polarity="limit"
        />
        <NutrientBar
          label="Saturated Fat"
          value={displaySatFat ?? null}
          unit="g"
          rdaReference={RDA_2000_KCAL.saturated_fat_g}
          concern={reality.sat_fat_severity}
          polarity="limit"
        />
        <NutrientBar
          label="Total Sugars"
          value={displaySugars ?? null}
          unit="g"
          rdaReference={RDA_2000_KCAL.sugars_g}
          concern={reality.sugar_severity}
          polarity="limit"
        />
        <NutrientBar
          label="Dietary Fiber"
          value={displayFiber ?? null}
          unit="g"
          rdaReference={RDA_2000_KCAL.fiber_g}
          polarity="beneficial"
        />
        <NutrientBar
          label="Protein"
          value={displayProtein ?? null}
          unit="g"
          rdaReference={RDA_2000_KCAL.proteins_g}
          polarity="beneficial"
        />
        <NutrientBar
          label="Sodium"
          value={displaySodium ?? null}
          unit="mg"
          rdaReference={RDA_2000_KCAL.sodium_mg}
          concern={reality.sodium_severity}
          polarity="limit"
          isEstimated={Boolean(macros.sodium_is_estimated)}
        />
      </div>
    </section>
  );
}
