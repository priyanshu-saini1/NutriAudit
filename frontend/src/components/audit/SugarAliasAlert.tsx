import { AlertTriangle, CheckCircle2, Info } from 'lucide-react';

import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import type { NutritionPortions, SeverityLevel, SugarResult, SugarSource } from '@/types/audit';

type SugarAliasAlertProps = {
  sugars: SugarResult;
  unitBasis: '100ml' | '100g';
  sugarSeverity?: SeverityLevel;
  portions?: NutritionPortions | null;
};

export function SugarAliasAlert({
  sugars,
  unitBasis,
  sugarSeverity = 'none',
  portions,
}: SugarAliasAlertProps) {
  const redThreshold = unitBasis === '100ml' ? 11.25 : 22.5;
  const medThreshold = unitBasis === '100ml' ? 2.5 : 5.0;

  const isHigh = sugarSeverity === 'high';
  const isMedium = sugarSeverity === 'medium';

  const tsp100 = sugars.total_g !== null ? (sugars.total_g / 4).toFixed(1) : null;
  const servingTsp =
    portions?.per_serving?.sugar_teaspoons !== null &&
    portions?.per_serving?.sugar_teaspoons !== undefined
      ? portions.per_serving.sugar_teaspoons.toFixed(1)
      : null;

  // Ordered sugar list: use sources_found if provided, otherwise merge plain + aliases cleanly
  const orderedSources: SugarSource[] =
    sugars.sources_found && sugars.sources_found.length > 0
      ? sugars.sources_found
      : [
          ...(sugars.plain_sugars ?? []).map((term): SugarSource => ({ term, kind: 'plain' })),
          ...sugars.aliases_found.map((term): SugarSource => ({ term, kind: 'alias' })),
        ];

  const hasSources = orderedSources.length > 0;

  const statusConfig = isHigh
    ? {
        boxClass: 'border-red-200 bg-red-50/75 text-red-900',
        headline: `High sugar (exceeds the ${redThreshold}g red threshold per ${unitBasis})`,
        Icon: AlertTriangle,
      }
    : isMedium
      ? {
          boxClass: 'border-amber-200 bg-amber-50/75 text-amber-900',
          headline: `Moderate sugar (above ${medThreshold}g per ${unitBasis})`,
          Icon: Info,
        }
      : sugars.total_g === null
        ? {
            boxClass: 'border-slate-300 bg-slate-50 text-slate-900',
            headline: 'Sugar grams missing on nutrition panel',
            Icon: Info,
          }
        : {
            boxClass: 'border-emerald-200 bg-emerald-50/75 text-emerald-900',
            headline: `Low sugar (within ≤${medThreshold}g per ${unitBasis})`,
            Icon: CheckCircle2,
          };

  const StatusIcon = statusConfig.Icon;

  return (
    <section
      aria-label="Sugar and its other names"
      className="rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#475063]">
            Sugar &amp; Its Other Names
          </h2>
          <GlossaryTooltip termKey="sugar_aliases" />
        </div>

        <span
          className={`font-mono text-sm font-bold tabular-nums ${
            isHigh ? 'text-[#B91C1C]' : isMedium ? 'text-[#B45309]' : 'text-[#282B42]'
          }`}
        >
          {sugars.total_g !== null
            ? `${sugars.total_g} g / ${unitBasis}`
            : 'Sugar amount missing'}
        </span>
      </div>

      {tsp100 !== null && (
        <p className="mt-1 text-sm text-[#475063]">
          Equals about <strong className="text-[#282B42]">{tsp100} teaspoons</strong> per{' '}
          {unitBasis}
          {servingTsp !== null && portions?.serving_size_label && (
            <>
              {' '}
              (<strong>{servingTsp} tsp</strong> per {portions.serving_size_label})
            </>
          )}
          .
        </p>
      )}

      <div className={`mt-3 rounded-md border p-3.5 ${statusConfig.boxClass}`}>
        <div className="flex items-start gap-2.5 text-sm font-semibold">
          <StatusIcon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{statusConfig.headline}</span>
        </div>

        {hasSources ? (
          <div className="mt-3 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wide opacity-90">
              Listed in ingredients order:
            </p>
            <div className="flex flex-wrap gap-2">
              {orderedSources.map((src) => (
                <span
                  key={`${src.kind}-${src.term}`}
                  className="inline-flex items-center gap-1.5 rounded border border-current/25 bg-white px-2.5 py-1 text-xs font-semibold capitalize text-[#282B42]"
                >
                  <span>{src.term}</span>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[11px] font-medium normal-case ${
                      src.kind === 'plain'
                        ? 'bg-slate-100 text-slate-700'
                        : 'bg-amber-100 text-amber-900'
                    }`}
                  >
                    {src.kind === 'plain' ? 'Plain sugar' : 'Other sugar name'}
                  </span>
                </span>
              ))}
            </div>
          </div>
        ) : (
          <p className="mt-2 text-base sm:text-sm">
            No added sugar names detected in the ingredients list.
          </p>
        )}
      </div>
    </section>
  );
}
