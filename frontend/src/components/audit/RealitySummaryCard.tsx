import { AlertOctagon, AlertTriangle, CheckCircle2 } from 'lucide-react';

import type { RealitySummary, SeverityLevel, VerdictType } from '@/types/audit';

type RealitySummaryCardProps = {
  reality: RealitySummary;
};

const VERDICT_THEME: Record<
  VerdictType,
  { badge: string; cardBorder: string; cardBg: string; Icon: typeof AlertOctagon }
> = {
  avoid: {
    badge: 'bg-[#EF4444] text-white',
    cardBorder: 'border-red-200',
    cardBg: 'bg-red-50/40',
    Icon: AlertOctagon,
  },
  limit: {
    badge: 'bg-[#F59E0B] text-white',
    cardBorder: 'border-amber-200',
    cardBg: 'bg-amber-50/40',
    Icon: AlertTriangle,
  },
  clean: {
    badge: 'bg-[#22C55E] text-white',
    cardBorder: 'border-emerald-200',
    cardBg: 'bg-emerald-50/40',
    Icon: CheckCircle2,
  },
};

const TSP_COLOR: Record<SeverityLevel, string> = {
  high: 'text-[#EF4444]',
  medium: 'text-[#B45309]',
  none: 'text-[#15803D]',
};

function VegMark({ status, note }: { status: 'veg' | 'non_veg'; note: string | null }) {
  const isNonVeg = status === 'non_veg';
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-2">
        <span
          aria-label={isNonVeg ? 'Non-Vegetarian' : 'Vegetarian'}
          className={`inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-[2px] border-2 bg-white ${
            isNonVeg ? 'border-[#8B261D]' : 'border-[#15803D]'
          }`}
        >
          {isNonVeg ? (
            <span className="h-0 w-0 border-x-[5px] border-b-[9px] border-x-transparent border-b-[#8B261D]" />
          ) : (
            <span className="h-2.5 w-2.5 rounded-full bg-[#15803D]" />
          )}
        </span>
        <span
          className={`font-mono text-xs font-bold tracking-wide ${
            isNonVeg ? 'text-[#8B261D]' : 'text-[#15803D]'
          }`}
        >
          {isNonVeg ? 'NON-VEG' : 'VEG'}
        </span>
      </div>
      {note && <span className="text-[11px] leading-tight text-[#525B6B]">{note}</span>}
    </div>
  );
}

export function RealitySummaryCard({ reality }: RealitySummaryCardProps) {
  const theme = VERDICT_THEME[reality.verdict];
  const { Icon } = theme;

  return (
    <section
      aria-label="Reality Summary"
      className={`rounded-md border p-4 ${theme.cardBorder} ${theme.cardBg}`}
    >
      <div className="grid gap-4 md:grid-cols-12 md:items-center">
        {/* Verdict Badge + Reason */}
        <div className="space-y-1.5 md:col-span-5">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 font-mono text-xs font-bold uppercase tracking-wider ${theme.badge}`}
            >
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              {reality.verdict_label}
            </span>
          </div>
          <p className="text-xs font-medium text-[#1A1A2E]">{reality.verdict_reason}</p>
        </div>

        {/* Sugar Teaspoon Count */}
        <div className="border-t border-[#E5E7EB] pt-3 md:col-span-2 md:border-l md:border-t-0 md:pl-4 md:pt-0">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-[#525B6B]">
            Sugar / {reality.unit_basis}
          </span>
          <div className="mt-0.5 flex items-baseline gap-1 font-mono tabular-nums">
            <span className={`text-xl font-bold ${TSP_COLOR[reality.sugar_severity]}`}>
              {reality.sugar_teaspoons !== null ? `${reality.sugar_teaspoons.toFixed(1)}` : '—'}
            </span>
            {reality.sugar_teaspoons !== null && (
              <span className="text-xs font-semibold text-[#1A1A2E]">tsp</span>
            )}
          </div>
          <span className="block text-[10px] text-[#525B6B]">1 tsp = 4 g sugar</span>
        </div>

        {/* Top 3 Ingredients by Weight */}
        <div className="border-t border-[#E5E7EB] pt-3 md:col-span-3 md:border-l md:border-t-0 md:pl-4 md:pt-0">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-[#525B6B]">
            Top 3 Ingredients (By Weight)
          </span>
          {reality.top_ingredients.length > 0 ? (
            <ol className="mt-1 space-y-0.5 text-xs text-[#1A1A2E]">
              {reality.top_ingredients.map((item, idx) => (
                <li key={`${idx}-${item}`} className="flex items-baseline gap-1.5">
                  <span className="shrink-0 font-mono text-[10px] font-bold text-[#6B7280]">
                    {idx + 1}.
                  </span>
                  <span className="min-w-0 break-words font-medium leading-snug">{item}</span>
                </li>
              ))}
            </ol>
          ) : (
            <span className="mt-1 block text-xs text-[#525B6B]">Unavailable</span>
          )}
        </div>

        {/* FSSAI Veg / Non-Veg Mark */}
        <div className="border-t border-[#E5E7EB] pt-3 md:col-span-2 md:border-l md:border-t-0 md:pl-4 md:pt-0">
          <span className="mb-1 block text-[10px] font-bold uppercase tracking-wider text-[#525B6B]">
            Dietary Mark
          </span>
          <VegMark status={reality.veg_status} note={reality.veg_note} />
        </div>
      </div>
    </section>
  );
}
