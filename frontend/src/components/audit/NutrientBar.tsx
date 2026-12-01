import { AlertTriangle, CheckCircle2, Info, Minus } from 'lucide-react';

import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import type { SeverityLevel } from '@/types/audit';

export type NutrientPolarity = 'limit' | 'beneficial' | 'neutral';

type NutrientBarProps = {
  label: string;
  value: number | null;
  unit: string;
  rdaReference?: number;
  concern?: SeverityLevel;
  polarity?: NutrientPolarity;
  isEstimated?: boolean;
};

export function NutrientBar({
  label,
  value,
  unit,
  rdaReference,
  concern = 'none',
  polarity = 'neutral',
  isEstimated = false,
}: NutrientBarProps) {
  const hasValue = value !== null && value !== undefined;
  const pct =
    hasValue && rdaReference && rdaReference > 0
      ? Math.min(100, Math.round((value / rdaReference) * 100))
      : 0;

  let barColor = 'bg-[#64748B]';
  let statusBadge: { text: string; cls: string; Icon: typeof Info } | null = null;

  if (hasValue) {
    if (polarity === 'limit') {
      if (concern === 'high') {
        barColor = 'bg-[#DC2626]';
        statusBadge = {
          text: 'High',
          cls: 'bg-red-50 text-red-900 border-red-200',
          Icon: AlertTriangle,
        };
      } else if (concern === 'medium') {
        barColor = 'bg-[#D97706]';
        statusBadge = {
          text: 'Moderate',
          cls: 'bg-amber-50 text-amber-900 border-amber-200',
          Icon: Info,
        };
      } else {
        barColor = 'bg-[#16A34A]';
        statusBadge = {
          text: 'Low',
          cls: 'bg-emerald-50 text-emerald-900 border-emerald-200',
          Icon: CheckCircle2,
        };
      }
    } else if (polarity === 'beneficial') {
      const meaningful =
        (label.toLowerCase().includes('fiber') || label.toLowerCase().includes('fibre'))
          ? value >= 3.0
          : value >= 5.0;
      if (meaningful) {
        barColor = 'bg-[#16A34A]';
        statusBadge = {
          text: 'Good',
          cls: 'bg-emerald-50 text-emerald-900 border-emerald-200',
          Icon: CheckCircle2,
        };
      } else {
        barColor = 'bg-[#94A3B8]';
        statusBadge = {
          text: 'Low amount',
          cls: 'bg-slate-100 text-slate-700 border-slate-200',
          Icon: Minus,
        };
      }
    }
  }

  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="font-medium text-[#282B42]">{label}</span>
          {isEstimated && (
            <span className="inline-flex items-center gap-0.5 rounded border border-slate-300 bg-slate-100 px-1.5 py-0.5 text-xs font-medium text-slate-800">
              Estimated from salt
              <GlossaryTooltip termKey="estimated_value" />
            </span>
          )}
          {statusBadge && (
            <span
              className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-xs font-semibold ${statusBadge.cls}`}
            >
              <statusBadge.Icon className="h-3 w-3 shrink-0" aria-hidden="true" />
              {statusBadge.text}
            </span>
          )}
        </div>

        <span className="font-mono text-sm tabular-nums text-[#282B42]">
          {hasValue ? (
            <>
              <strong>
                {value.toFixed(unit === 'kcal' || unit === 'mg' ? 0 : 1)} {unit}
              </strong>
              {rdaReference && (
                <span className="ml-1.5 text-xs text-[#475063]">{pct}% daily</span>
              )}
            </>
          ) : (
            <span className="text-[#475063]">Not listed</span>
          )}
        </span>
      </div>

      <div className="h-2 w-full overflow-hidden rounded-full bg-[#E5E7EB]">
        {hasValue && (
          <div
            className={`h-full rounded-full transition-all duration-300 ${barColor}`}
            style={{ width: `${Math.max(pct, value > 0 ? 4 : 0)}%` }}
          />
        )}
      </div>
    </div>
  );
}
