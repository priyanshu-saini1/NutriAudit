import { AlertTriangle, CheckCircle2, Info } from 'lucide-react';

import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import { CONFIDENCE_META, NOVA_META } from '@/lib/constants';
import type { ConfidenceTier, NOVAResult } from '@/types/audit';

type NOVABadgeProps = {
  nova: NOVAResult;
  confidenceTier?: ConfidenceTier;
};

export function NOVABadge({ nova, confidenceTier }: NOVABadgeProps) {
  const meta = NOVA_META[nova.group];
  const derivedTier: ConfidenceTier =
    confidenceTier ??
    (nova.confidence >= 0.8 ? 'high' : nova.confidence >= 0.5 ? 'medium' : 'low');
  const confMeta = CONFIDENCE_META[derivedTier];

  const Icon =
    nova.group === 1 || nova.group === 2
      ? CheckCircle2
      : nova.group === 3
        ? Info
        : AlertTriangle;

  return (
    <div
      role="status"
      aria-label={`NOVA Group ${nova.group}: ${nova.label}`}
      className={`rounded-md border p-4 ${meta.badgeBg} ${meta.borderColor}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <Icon className={`h-5 w-5 shrink-0 ${meta.badgeText}`} aria-hidden="true" />
          <span className={`font-display text-base font-bold ${meta.badgeText}`}>
            {meta.title}
          </span>
          <GlossaryTooltip termKey="nova" />
        </div>

        <div className="flex items-center gap-1">
          <span
            className={`rounded border px-2.5 py-1 text-xs font-semibold ${confMeta.badgeClass}`}
          >
            {confMeta.label}
          </span>
          <GlossaryTooltip termKey="confidence" />
        </div>
      </div>

      <p className="mt-1.5 text-base leading-relaxed text-[#282B42]">{meta.summary}</p>

      {nova.evidence.length > 0 && (
        <div className="mt-3 border-t border-black/10 pt-2.5">
          <span className="text-xs font-bold uppercase tracking-wider text-[#475063]">
            Why this processing level:
          </span>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {nova.evidence.map((item) => (
              <span
                key={item}
                className="rounded border border-black/15 bg-white px-2.5 py-1 text-xs font-medium text-[#282B42]"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
