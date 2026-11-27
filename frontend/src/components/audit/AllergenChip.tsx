import { ALLERGEN_LABELS } from '@/lib/constants';

type AllergenChipProps = {
  allergen: string;
  present: boolean;
};

export function AllergenChip({ allergen, present }: AllergenChipProps) {
  const label = ALLERGEN_LABELS[allergen] ?? allergen;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-medium ${
        present
          ? 'border-[#F59E0B] bg-[#FEF3C7] text-amber-950 font-semibold'
          : 'border-[#E5E7EB] bg-[#F8F9FA] text-[#6B7280]'
      }`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${present ? 'bg-amber-600' : 'bg-[#D1D5DB]'}`}
        aria-hidden="true"
      />
      {label}
    </span>
  );
}
