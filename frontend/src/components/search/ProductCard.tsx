import { ArrowRight, Package } from 'lucide-react';
import { Link } from 'react-router-dom';

import { NOVA_META } from '@/lib/constants';
import type { NOVAGroup, ProductStub } from '@/types/audit';

type ProductCardProps = {
  product: ProductStub;
};

function isValidNovaGroup(group: number | null): group is NOVAGroup {
  return group === 1 || group === 2 || group === 3 || group === 4;
}

export function ProductCard({ product }: ProductCardProps) {
  const isIndianBarcode = product.barcode.startsWith('890');
  const novaMeta = isValidNovaGroup(product.nova_group) ? NOVA_META[product.nova_group] : null;

  return (
    <Link
      to={`/audit/${product.barcode}`}
      className="group flex items-center justify-between gap-4 rounded-md border border-[#E5E7EB] bg-white p-3.5 transition-all hover:border-[#1A1A2E] hover:bg-[#F8F9FA]"
    >
      <div className="flex min-w-0 items-center gap-3.5">
        {product.image_url ? (
          <img
            src={product.image_url}
            alt={product.product_name}
            loading="lazy"
            className="h-14 w-14 shrink-0 rounded border border-[#E5E7EB] bg-white object-contain p-1"
          />
        ) : (
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded border border-[#E5E7EB] bg-[#F8F9FA] text-[#9CA3AF]">
            <Package className="h-5 w-5" aria-hidden="true" />
          </div>
        )}

        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="truncate text-sm font-semibold text-[#1A1A2E]">
              {product.product_name}
            </h3>
            {novaMeta && (
              <span
                className={`inline-flex items-center rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold ${novaMeta.badgeBg} ${novaMeta.badgeText}`}
              >
                NOVA {product.nova_group}
              </span>
            )}
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-[#525B6B]">
            {product.brands && <span className="truncate font-medium">{product.brands}</span>}
            <span className="font-mono tabular-nums text-[11px] text-[#6B7280]">
              {product.barcode}
            </span>
            {isIndianBarcode && (
              <span className="rounded bg-[#F3F4F6] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[#374151]">
                IN 890
              </span>
            )}
          </div>
        </div>
      </div>

      <span className="inline-flex shrink-0 items-center gap-1.5 rounded border border-[#E5E7EB] bg-white px-3 py-1.5 text-xs font-medium text-[#1A1A2E] transition-colors group-hover:border-[#1A1A2E] group-hover:bg-[#1A1A2E] group-hover:text-white">
        Audit
        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
      </span>
    </Link>
  );
}
