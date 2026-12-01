import { ALLERGEN_LABELS } from '@/lib/constants';

type AllergenChipProps = {
  allergen: string;
  present?: boolean;
  variant?: 'confirmed' | 'may_contain';
};

export function AllergenChip({
  allergen,
  present = false,
  variant = 'confirmed',
}: AllergenChipProps) {
  const label = ALLERGEN_LABELS[allergen] ?? allergen;
  const active = present;

  const style = !active
    ? 'border-[#E5E7EB] bg-[#F8F9FA] text-[#525B6B]'
    : variant === 'may_contain'
      ? 'border-slate-300 bg-slate-100 text-slate-800'
      : 'border-amber-300 bg-amber-50 text-amber-900';

  const dotStyle = !active
    ? 'bg-[#9CA3AF]'
    : variant === 'may_contain'
      ? 'bg-slate-600'
      : 'bg-[#D97706]';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-3 py-1.5 text-sm font-semibold sm:text-xs ${style}`}
    >
      <span className={`h-2 w-2 rounded-full ${dotStyle}`} aria-hidden="true" />
      {label}
    </span>
  );
}
