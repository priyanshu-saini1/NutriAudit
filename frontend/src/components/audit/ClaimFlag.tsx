import { CheckCircle2, HelpCircle, XCircle } from 'lucide-react';

import type { ClaimResult } from '@/types/audit';

type ClaimFlagProps = {
  item: ClaimResult;
};

const STYLES = {
  FALSE: {
    container: 'border-red-200 bg-red-50/75 text-red-900',
    badge: 'bg-[#DC2626] text-white',
    label: 'MISLEADING',
    Icon: XCircle,
  },
  TRUE: {
    container: 'border-emerald-200 bg-emerald-50/75 text-emerald-900',
    badge: 'bg-[#15803D] text-white',
    label: 'VERIFIED',
    Icon: CheckCircle2,
  },
  UNVERIFIABLE: {
    container: 'border-amber-200 bg-amber-50/75 text-amber-900',
    badge: 'bg-[#B45309] text-white',
    label: 'UNVERIFIED',
    Icon: HelpCircle,
  },
} as const;

export function ClaimFlag({ item }: ClaimFlagProps) {
  const cfg = STYLES[item.verdict];
  const Icon = cfg.Icon;

  return (
    <div className={`rounded-md border p-3.5 ${cfg.container}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="text-base font-semibold text-[#282B42]">“{item.claim}”</span>
        </div>
        <span className={`rounded px-2.5 py-0.5 text-xs font-bold tracking-wider ${cfg.badge}`}>
          {cfg.label}
        </span>
      </div>
      <p className="mt-1.5 text-sm leading-relaxed text-[#282B42]">{item.reason}</p>
    </div>
  );
}
