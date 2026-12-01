import { Info, ShieldAlert } from 'lucide-react';

import { ClaimFlag } from '@/components/audit/ClaimFlag';
import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import type { ClaimAuditStatus, ClaimResult } from '@/types/audit';

type ClaimAuditCardProps = {
  claims: ClaimResult[];
  status?: ClaimAuditStatus;
};

export function ClaimAuditCard({ claims, status }: ClaimAuditCardProps) {
  const effectiveStatus: ClaimAuditStatus =
    status ?? (claims.length > 0 ? 'checked' : 'none_detected');

  const hasFalse = claims.some((c) => c.verdict === 'FALSE');

  return (
    <section
      aria-label="Front-of-pack claim check"
      className="rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#475063]">
            Front-of-Pack Claim Audit
          </h2>
          <GlossaryTooltip termKey="claims" />
        </div>

        {effectiveStatus === 'checked' && (
          <span
            className={`rounded px-2.5 py-0.5 text-xs font-semibold ${
              hasFalse ? 'bg-red-100 text-red-900' : 'bg-emerald-100 text-emerald-900'
            }`}
          >
            {claims.length} claim{claims.length === 1 ? '' : 's'} checked
          </span>
        )}
      </div>

      {effectiveStatus === 'checked' && claims.length > 0 && (
        <div className="mt-3 space-y-2.5">
          {claims.map((claim) => (
            <ClaimFlag key={claim.claim} item={claim} />
          ))}
        </div>
      )}

      {effectiveStatus === 'none_detected' && (
        <div className="mt-2.5 flex items-start gap-2.5 rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-3 text-sm text-[#475063]">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#475063]" aria-hidden="true" />
          <p className="text-base sm:text-sm">
            No marketing health claims (like “Sugar Free”, “No Added Sugar”, “Low Fat”, or “Whole
            Grain”) were detected in this product’s name or tags.
          </p>
        </div>
      )}

      {effectiveStatus === 'unavailable' && (
        <div className="mt-2.5 flex items-start gap-2.5 rounded-md border border-amber-200 bg-amber-50/75 p-3 text-sm text-amber-900">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <p className="text-base sm:text-sm">
            Claims could not be checked because both ingredients and nutrition values are missing
            from this record.
          </p>
        </div>
      )}
    </section>
  );
}
