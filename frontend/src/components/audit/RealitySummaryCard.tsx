import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  Info,
  ShieldCheck,
} from 'lucide-react';
import { useState } from 'react';

import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import type { NutritionPortions, RealitySummary, VerdictType } from '@/types/audit';

type RealitySummaryCardProps = {
  reality: RealitySummary;
  portions?: NutritionPortions | null;
};

const VERDICT_STYLES: Readonly<
  Record<
    VerdictType,
    {
      bannerBg: string;
      bannerBorder: string;
      badgeBg: string;
      Icon: typeof CheckCircle2;
    }
  >
> = {
  avoid: {
    bannerBg: 'bg-red-50/75',
    bannerBorder: 'border-red-200',
    badgeBg: 'bg-[#DC2626] text-white',
    Icon: AlertTriangle,
  },
  limit: {
    bannerBg: 'bg-amber-50/75',
    bannerBorder: 'border-amber-200',
    badgeBg: 'bg-[#B45309] text-white',
    Icon: Info,
  },
  clean: {
    bannerBg: 'bg-emerald-50/75',
    bannerBorder: 'border-emerald-200',
    badgeBg: 'bg-[#15803D] text-white',
    Icon: CheckCircle2,
  },
};

export function RealitySummaryCard({ reality, portions }: RealitySummaryCardProps) {
  const [showBreakdown, setShowBreakdown] = useState(false);
  const style = VERDICT_STYLES[reality.verdict];
  const VerdictIcon = style.Icon;
  const factors = reality.verdict_breakdown ?? [];
  const servingTsp = portions?.per_serving?.sugar_teaspoons ?? null;

  const sugarColor =
    reality.sugar_severity === 'high'
      ? 'text-[#B91C1C]'
      : reality.sugar_severity === 'medium'
        ? 'text-[#B45309]'
        : 'text-[#15803D]';

  return (
    <section
      aria-label="Plain-English product summary"
      className={`rounded-md border p-4 sm:p-5 ${style.bannerBorder} ${style.bannerBg}`}
    >
      {/* Top verdict + dietary mark row */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded px-3 py-1 text-xs font-bold uppercase tracking-wider ${style.badgeBg}`}
            >
              <VerdictIcon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {reality.verdict_label}
            </span>
          </div>

          {reality.plain_summary ? (
            <p className="text-base leading-relaxed font-medium text-[#1E2235]">
              {reality.plain_summary}
            </p>
          ) : (
            <p className="text-base leading-relaxed font-medium text-[#1E2235]">
              {reality.verdict_reason}
            </p>
          )}
        </div>

        {/* Tri-state FSSAI dietary symbol */}
        <div className="shrink-0 rounded-md border border-[#E5E7EB] bg-white p-3 sm:max-w-[230px]">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-wide text-[#475063]">
              Dietary Mark
            </span>
            <GlossaryTooltip termKey="dietary_mark" />
          </div>

          {reality.veg_status === 'non_veg' ? (
            <div
              aria-label="Non-Vegetarian"
              className="mt-1 flex items-center gap-2 text-sm font-bold text-[#B91C1C]"
            >
              <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border-2 border-[#B91C1C] bg-white">
                <span className="h-0 w-0 border-x-[4px] border-b-[7px] border-x-transparent border-b-[#B91C1C]" />
              </span>
              NON-VEG
            </div>
          ) : reality.veg_status === 'ambiguous' ? (
            <div
              aria-label="Check pack symbol — possible animal-derived additive"
              className="mt-1 flex items-center gap-2 text-sm font-bold text-[#B45309]"
            >
              <HelpCircle className="h-4 w-4 shrink-0 text-[#B45309]" aria-hidden="true" />
              Check pack symbol
            </div>
          ) : (
            <div
              aria-label="Vegetarian"
              className="mt-1 flex items-center gap-2 text-sm font-bold text-[#15803D]"
            >
              <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border-2 border-[#15803D] bg-white">
                <span className="h-2 w-2 rounded-full bg-[#15803D]" />
              </span>
              VEG
            </div>
          )}

          {reality.veg_note && (
            <p className="mt-1 text-xs leading-snug text-[#475063]">{reality.veg_note}</p>
          )}
        </div>
      </div>

      {/* Category context callout (e.g. infant formula, cooking fat, dry supplement) */}
      {reality.category_note && (
        <div className="mt-3 flex items-start gap-2 rounded-md border border-[#D1D5DB] bg-white px-3.5 py-2.5 text-sm text-[#282B42]">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#282B42]" aria-hidden="true" />
          <span>{reality.category_note}</span>
        </div>
      )}

      {/* Key numbers strip: Sugar tsp + Top 3 main ingredients */}
      <div className="mt-4 grid gap-4 border-t border-black/10 pt-4 sm:grid-cols-12">
        <div className="sm:col-span-5">
          <p className="text-xs font-bold uppercase tracking-wider text-[#475063]">
            Sugar / {reality.unit_basis}
          </p>
          {reality.sugar_teaspoons !== null ? (
            <div className="mt-1 flex flex-wrap items-baseline gap-x-2 gap-y-1">
              <span className={`font-display text-2xl font-bold tabular-nums ${sugarColor}`}>
                {reality.sugar_teaspoons.toFixed(1)}
              </span>
              <span className="text-sm font-medium text-[#282B42]">teaspoons sugar</span>
              {servingTsp !== null && portions?.per_serving && (
                <span className="w-full text-sm text-[#475063]">
                  About <strong className="text-[#282B42]">{servingTsp.toFixed(1)} tsp</strong> per{' '}
                  {portions.serving_size_label ?? 'serving'}
                </span>
              )}
              <span className="w-full text-xs text-[#475063]">1 level teaspoon ≈ 4g sugar</span>
            </div>
          ) : (
            <p className="mt-1 text-base text-[#475063]">Not listed on pack record</p>
          )}
        </div>

        <div className="sm:col-span-7">
          <p className="text-xs font-bold uppercase tracking-wider text-[#475063]">
            Main Ingredients (Most to Least)
          </p>
          {reality.top_ingredients.length > 0 ? (
            <ol className="mt-1.5 space-y-1 text-base text-[#282B42]">
              {reality.top_ingredients.map((ing, idx) => (
                <li key={`${idx}-${ing}`} className="flex items-baseline gap-2">
                  <span className="font-mono text-xs font-bold text-[#475063]">{idx + 1}.</span>
                  <span className="font-medium leading-snug">{ing}</span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="mt-1.5 text-base text-[#475063]">Ingredient list unavailable</p>
          )}
        </div>
      </div>

      {/* Positive highlights if present */}
      {reality.positive_notes && reality.positive_notes.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2 border-t border-black/10 pt-3">
          {reality.positive_notes.map((note) => (
            <span
              key={note}
              className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-white px-3 py-1 text-xs font-semibold text-emerald-900"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
              {note}
            </span>
          ))}
        </div>
      )}

      {/* Expandable "Why this rating?" breakdown */}
      {factors.length > 0 && (
        <div className="mt-4 border-t border-black/10 pt-3">
          <button
            type="button"
            aria-expanded={showBreakdown}
            onClick={() => setShowBreakdown((prev) => !prev)}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-md border border-[#D1D5DB] bg-white px-3.5 py-2 text-sm font-semibold text-[#282B42] transition-colors hover:bg-[#F8F9FA]"
          >
            {showBreakdown ? (
              <ChevronUp className="h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronDown className="h-4 w-4" aria-hidden="true" />
            )}
            Why this rating? ({factors.length} factors)
          </button>

          {showBreakdown && (
            <div className="mt-3 space-y-2.5">
              {factors.map((factor) => {
                const badgeCls =
                  factor.severity === 'high'
                    ? 'bg-red-100 text-red-900'
                    : factor.severity === 'medium'
                      ? 'bg-amber-100 text-amber-900'
                      : factor.severity === 'positive'
                        ? 'bg-emerald-100 text-emerald-900'
                        : 'bg-slate-100 text-slate-800';
                return (
                  <div
                    key={factor.label}
                    className="rounded-md border border-[#E5E7EB] bg-white p-3 text-sm"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-[#282B42]">{factor.label}</span>
                      <span className={`rounded px-2 py-0.5 font-mono text-xs font-semibold ${badgeCls}`}>
                        {factor.observed}
                      </span>
                    </div>
                    <p className="mt-1 text-sm text-[#475063]">{factor.impact}</p>
                    <div className="mt-1.5 flex flex-wrap justify-between gap-2 text-xs text-[#525B6B]">
                      <span>Rule: {factor.threshold}</span>
                      <span>Source: {factor.source}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
