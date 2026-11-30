import { AlertOctagon, AlertTriangle, CheckCircle2 } from 'lucide-react';

import type { SeverityLevel, SugarResult } from '@/types/audit';

type SugarAliasAlertProps = {
  sugars: SugarResult;
  unitBasis: '100ml' | '100g';
  sugarSeverity: SeverityLevel;
};

export function SugarAliasAlert({ sugars, unitBasis, sugarSeverity }: SugarAliasAlertProps) {
  const hasAliases = sugars.aliases_found.length > 0;
  const highLimit = unitBasis === '100ml' ? '11.25g' : '22.5g';
  const medLimit = unitBasis === '100ml' ? '2.5g' : '5g';

  const isRed = sugarSeverity === 'high';
  const isAmber = !isRed && (sugarSeverity === 'medium' || hasAliases);

  return (
    <section className="rounded-md border border-[#E5E7EB] bg-white p-4">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
          Sugar &amp; Sweetener Aliases
        </h3>
        <span
          className={`font-mono text-xs font-bold tabular-nums ${
            isRed ? 'text-[#EF4444]' : isAmber ? 'text-[#B45309]' : 'text-[#15803D]'
          }`}
        >
          {sugars.total_g !== null ? `${sugars.total_g.toFixed(1)} g / ${unitBasis}` : 'Sugars N/A'}
        </span>
      </div>

      {isRed ? (
        <div className="mt-3 rounded border border-red-200 bg-red-50 p-3">
          <div className="flex items-start gap-2 text-xs text-red-900">
            <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-[#EF4444]" aria-hidden="true" />
            <div>
              <p className="font-semibold">
                High {unitBasis === '100ml' ? 'liquid ' : ''}sugar ({sugars.total_g?.toFixed(1)}g /{' '}
                {unitBasis} exceeds the {highLimit} red threshold)
              </p>
              {hasAliases ? (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {sugars.aliases_found.map((alias) => (
                    <span
                      key={alias}
                      className="rounded border border-red-300 bg-white px-2 py-0.5 font-mono text-[11px] font-medium text-[#282B42]"
                    >
                      {alias}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="mt-1 text-[11px] text-red-800">
                  Direct sugar listed without alternate syrup aliases.
                </p>
              )}
            </div>
          </div>
        </div>
      ) : isAmber ? (
        <div className="mt-3 rounded border border-amber-200 bg-amber-50 p-3">
          <div className="flex items-start gap-2 text-xs text-amber-950">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#F59E0B]" aria-hidden="true" />
            <div>
              <p className="font-semibold">
                {hasAliases
                  ? `${sugars.aliases_found.length} hidden sugar ${
                      sugars.aliases_found.length === 1 ? 'alias' : 'aliases'
                    } detected`
                  : `Moderate sugar (${sugars.total_g?.toFixed(1)}g / ${unitBasis} exceeds ${medLimit} low-sugar threshold)`}
              </p>
              {hasAliases && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {sugars.aliases_found.map((alias) => (
                    <span
                      key={alias}
                      className="rounded border border-amber-300 bg-white px-2 py-0.5 font-mono text-[11px] font-medium text-[#282B42]"
                    >
                      {alias}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="mt-3 flex items-center gap-2 rounded border border-emerald-200 bg-emerald-50/50 px-3 py-2 text-xs text-emerald-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-[#22C55E]" aria-hidden="true" />
          <span>Low sugar (&le;{medLimit} / {unitBasis}) and no hidden sweetener aliases detected.</span>
        </div>
      )}
    </section>
  );
}
