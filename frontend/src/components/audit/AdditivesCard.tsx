import { Info } from 'lucide-react';
import { useState } from 'react';

import { AdditiveRow } from '@/components/audit/AdditiveRow';
import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import type { AdditiveEntry, AdditiveSummary } from '@/types/audit';

type AdditivesCardProps = {
  additives: AdditiveEntry[];
  summary?: AdditiveSummary;
};

const INITIAL_LIMIT = 6;

export function AdditivesCard({ additives, summary }: AdditivesCardProps) {
  const [showAll, setShowAll] = useState(false);

  const confirmed = additives.filter((a) => a.presence !== 'alternative');
  const alternatives = additives.filter((a) => a.presence === 'alternative');

  const altGroups = new Map<string, AdditiveEntry[]>();
  for (const item of alternatives) {
    const key = item.alternative_group ?? 'alt-group';
    const existing = altGroups.get(key) ?? [];
    existing.push(item);
    altGroups.set(key, existing);
  }

  const visibleConfirmed = showAll ? confirmed : confirmed.slice(0, INITIAL_LIMIT);
  const hiddenCount = Math.max(0, confirmed.length - visibleConfirmed.length);

  const declaredCount = summary?.declared_count ?? additives.length;
  const matchedCount = summary?.detected_count ?? additives.length;

  return (
    <section
      aria-label="Food additives and INS codes"
      className="rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#475063]">
            Additives &amp; E-Numbers
          </h2>
          <GlossaryTooltip termKey="ins_e_number" />
        </div>

        <span className="font-mono text-xs font-semibold tabular-nums text-[#282B42]">
          {declaredCount === matchedCount
            ? `${matchedCount} detected`
            : `${declaredCount} declared · ${matchedCount} listed`}
        </span>
      </div>

      {summary?.reconciliation_note && (
        <div className="mt-2.5 flex items-start gap-2 rounded border border-amber-200 bg-amber-50/75 px-3 py-2 text-xs text-amber-900">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{summary.reconciliation_note}</span>
        </div>
      )}

      {additives.length === 0 ? (
        <p className="mt-3 text-base text-[#475063] sm:text-sm">
          No regulated INS or E-number additives were found in the ingredient list.
        </p>
      ) : (
        <div className="mt-3 space-y-4">
          {visibleConfirmed.length > 0 && (
            <ul className="divide-y divide-[#E5E7EB]">
              {visibleConfirmed.map((entry) => (
                <AdditiveRow key={`${entry.ins}-${entry.raw_code ?? ''}`} additive={entry} />
              ))}
            </ul>
          )}

          {hiddenCount > 0 && (
            <button
              type="button"
              onClick={() => setShowAll(true)}
              className="inline-flex min-h-[44px] w-full items-center justify-center rounded-md border border-[#D1D5DB] bg-[#F8F9FA] px-4 py-2 text-sm font-semibold text-[#282B42] hover:border-[#282B42]"
            >
              Show {hiddenCount} more additives
            </button>
          )}

          {Array.from(altGroups.entries()).map(([groupId, items]) => (
            <div
              key={groupId}
              className="rounded-md border border-amber-200 bg-amber-50/50 p-3"
            >
              <p className="mb-2 text-xs font-bold uppercase tracking-wide text-amber-900">
                One of these (pack does not specify which):{' '}
                {items.map((item) => item.ins).join(' or ')}
              </p>
              <ul className="divide-y divide-amber-200/70">
                {items.map((entry) => (
                  <AdditiveRow key={`${groupId}-${entry.ins}`} additive={entry} />
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
