import { CONCERN_META } from '@/lib/constants';
import type { AdditiveEntry } from '@/types/audit';

type AdditiveRowProps = {
  additive: AdditiveEntry;
};

export function AdditiveRow({ additive }: AdditiveRowProps) {
  const meta = CONCERN_META[additive.concern] ?? CONCERN_META.low;

  return (
    <tr className="border-t border-[#E5E7EB] align-top">
      <td className="whitespace-nowrap py-2.5 pr-3 font-mono text-xs font-semibold text-[#1A1A2E]">
        {additive.ins}
      </td>
      <td className="py-2.5 pr-3">
        <div className="text-xs font-semibold text-[#1A1A2E]">{additive.name}</div>
        <div className="mt-0.5 text-[11px] text-[#525B6B]">{additive.function}</div>
        {additive.note && (
          <p className="mt-1 text-[11px] leading-snug text-[#525B6B]">{additive.note}</p>
        )}
      </td>
      <td className="whitespace-nowrap py-2.5 text-right">
        <span
          className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-[11px] font-medium ${meta.badgeClass}`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />
          {meta.label}
        </span>
      </td>
    </tr>
  );
}
