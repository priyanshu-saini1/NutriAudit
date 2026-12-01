import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, HelpCircle, Info } from 'lucide-react';
import { useState } from 'react';

import { CONCERN_META } from '@/lib/constants';
import type { AdditiveEntry, ConcernLevel } from '@/types/audit';

type AdditiveRowProps = {
  additive: AdditiveEntry;
};

const CONCERN_ICONS: Readonly<Record<ConcernLevel, typeof Info>> = {
  high: AlertTriangle,
  medium: Info,
  unknown: HelpCircle,
  low: CheckCircle2,
  none: CheckCircle2,
};

export function AdditiveRow({ additive }: AdditiveRowProps) {
  const [expanded, setExpanded] = useState(false);
  const meta = CONCERN_META[additive.concern] ?? CONCERN_META.unknown;
  const ConcernIcon = CONCERN_ICONS[additive.concern] ?? HelpCircle;

  const hasDetail = Boolean(
    additive.why || additive.typical_uses || additive.source || additive.note,
  );

  return (
    <li className="py-3 first:pt-0 last:pb-0">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-[#F3F4F6] px-2 py-0.5 font-mono text-xs font-bold text-[#282B42]">
              {additive.ins}
            </span>
            <span className="text-base font-semibold text-[#282B42] sm:text-sm">
              {additive.name}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#475063]">
            <span>Role: {additive.function}</span>
            {additive.raw_code && <span>Printed as: {additive.raw_code}</span>}
          </div>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-semibold ${meta.badgeClass}`}
          >
            <ConcernIcon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            {meta.label}
          </span>

          {hasDetail && (
            <button
              type="button"
              aria-expanded={expanded}
              aria-label={`Why ${additive.ins}?`}
              onClick={() => setExpanded((prev) => !prev)}
              className="inline-flex min-h-[44px] items-center gap-1 rounded border border-[#D1D5DB] bg-white px-3 py-1.5 text-xs font-semibold text-[#282B42] transition-colors hover:bg-[#F8F9FA]"
            >
              Why?
              {expanded ? (
                <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
              )}
            </button>
          )}
        </div>
      </div>

      {expanded && hasDetail && (
        <div className="mt-2.5 rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-3 text-sm text-[#282B42]">
          <p className="leading-relaxed">{additive.why ?? additive.note}</p>
          {additive.typical_uses && (
            <p className="mt-1.5 text-xs text-[#475063]">
              <strong>Commonly used in:</strong> {additive.typical_uses}
            </p>
          )}
          {additive.source && (
            <p className="mt-1 text-xs text-[#525B6B]">
              <strong>Reference:</strong> {additive.source}
            </p>
          )}
        </div>
      )}
    </li>
  );
}
