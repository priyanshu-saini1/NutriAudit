import { ArrowRight, Sparkles } from 'lucide-react';
import { Link } from 'react-router-dom';

import type { AlternativeProduct } from '@/types/audit';

type BetterAlternativesCardProps = {
  alternatives: AlternativeProduct[];
};

export function BetterAlternativesCard({ alternatives }: BetterAlternativesCardProps) {
  if (!alternatives || alternatives.length < 2) {
    return null;
  }

  return (
    <section
      aria-label="Better alternatives in the same category"
      className="rounded-md border border-emerald-200 bg-emerald-50/50 p-4 sm:p-5"
    >
      <div className="flex items-center gap-2">
        <Sparkles className="h-4 w-4 text-emerald-700" aria-hidden="true" />
        <h2 className="text-sm font-bold uppercase tracking-wider text-emerald-950">
          Simpler Options in This Category
        </h2>
      </div>
      <p className="mt-1 text-sm text-[#475063]">
        Products in our catalog with fewer additives or lower sugar/saturated fat:
      </p>

      <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
        {alternatives.map((item) => (
          <Link
            key={item.barcode}
            to={`/audit/${item.barcode}`}
            className="group flex min-h-[44px] flex-col justify-between rounded-md border border-emerald-200 bg-white p-3 transition-colors hover:border-[#282B42]"
          >
            <div>
              <span
                className={`inline-block rounded px-2 py-0.5 text-[11px] font-bold uppercase ${
                  item.verdict === 'clean'
                    ? 'bg-emerald-100 text-emerald-900'
                    : 'bg-amber-100 text-amber-900'
                }`}
              >
                {item.verdict_label}
              </span>
              <p className="mt-1.5 text-sm font-bold text-[#282B42] group-hover:underline">
                {item.product_name}
              </p>
              {item.brands && <p className="text-xs text-[#475063]">{item.brands}</p>}
              <p className="mt-1 text-xs text-[#475063]">{item.reason}</p>
            </div>
            <span className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-[#282B42]">
              View check <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </span>
          </Link>
        ))}
      </div>
    </section>
  );
}
