import { ShieldAlert, ShieldCheck } from 'lucide-react';

import { NOVA_META } from '@/lib/constants';
import type { NOVAGroup, NOVAResult } from '@/types/audit';

type NOVABadgeProps = {
  nova: NOVAResult;
  compact?: boolean;
};

export function NOVABadge({ nova, compact = false }: NOVABadgeProps) {
  const group: NOVAGroup = nova.group;
  const meta = NOVA_META[group];

  if (compact) {
    return (
      <span
        role="status"
        aria-label={`NOVA Group ${group}: ${nova.label}`}
        className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 font-mono text-xs font-semibold ${meta.badgeBg} ${meta.badgeText} ${meta.borderColor}`}
      >
        <span>NOVA {group}</span>
        <span className="font-sans font-medium">{nova.label}</span>
      </span>
    );
  }

  return (
    <section
      role="status"
      aria-label={`NOVA Group ${group}: ${nova.label}`}
      className={`rounded-md border p-4 ${meta.badgeBg} ${meta.borderColor}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-2.5">
          {group === 4 ? (
            <ShieldAlert className={`mt-0.5 h-5 w-5 shrink-0 ${meta.badgeText}`} aria-hidden="true" />
          ) : (
            <ShieldCheck className={`mt-0.5 h-5 w-5 shrink-0 ${meta.badgeText}`} aria-hidden="true" />
          )}
          <div>
            <h2 className={`font-display text-balance text-sm font-bold tracking-tight ${meta.badgeText}`}>
              {meta.title}
            </h2>
            <p className={`mt-1 text-xs leading-relaxed ${meta.badgeText}`}>{meta.summary}</p>
          </div>
        </div>
        <span className="shrink-0 rounded border border-current/20 bg-white/75 px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-[#282B42]">
          {Math.round(nova.confidence * 100)}% conf
        </span>
      </div>

      {nova.evidence.length > 0 && (
        <div className="mt-3 border-t border-current/15 pt-2.5">
          <span className={`block text-[11px] font-semibold uppercase tracking-wide ${meta.badgeText}`}>
            Trigger Evidence
          </span>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {nova.evidence.map((ev) => (
              <span
                key={ev}
                className="rounded border border-current/20 bg-white/85 px-2 py-0.5 font-mono text-[11px] font-medium text-[#282B42]"
              >
                {ev}
              </span>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
