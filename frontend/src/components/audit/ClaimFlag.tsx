import { CheckCircle2, HelpCircle, XCircle } from 'lucide-react';

import type { ClaimResult } from '@/types/audit';

type ClaimFlagProps = {
  item: ClaimResult;
};

const VERDICT_STYLES = {
  FALSE: {
    container: 'border-red-200 bg-red-50/70',
    badge: 'bg-[#EF4444] text-white',
    label: 'MISLEADING',
    Icon: XCircle,
  },
  TRUE: {
    container: 'border-emerald-200 bg-emerald-50/60',
    badge: 'bg-[#22C55E] text-white',
    label: 'VERIFIED',
    Icon: CheckCircle2,
  },
  UNVERIFIABLE: {
    container: 'border-[#E5E7EB] bg-[#F8F9FA]',
    badge: 'bg-[#6B7280] text-white',
    label: 'UNVERIFIABLE',
    Icon: HelpCircle,
  },
} as const;

export function ClaimFlag({ item }: ClaimFlagProps) {
  const style = VERDICT_STYLES[item.verdict];
  const { Icon } = style;

  return (
    <div className={`rounded border p-3 ${style.container}`}>
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-[#282B42]">
          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>&ldquo;{item.claim}&rdquo;</span>
        </div>
        <span className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${style.badge}`}>
          {style.label}
        </span>
      </div>
      <p className="mt-1.5 text-xs leading-relaxed text-[#374151]">{item.reason}</p>
    </div>
  );
}
