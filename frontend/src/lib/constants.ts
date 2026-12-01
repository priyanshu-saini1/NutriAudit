import type { ConcernLevel, ConfidenceTier, NOVAGroup } from '@/types/audit';

export const BARCODE_PATTERN = /^\d{8,14}$/;

export const ALLERGEN_LABELS: Readonly<Record<string, string>> = {
  gluten: 'Gluten / Wheat',
  milk: 'Dairy / Milk',
  soybeans: 'Soy',
  peanuts: 'Peanuts',
  nuts: 'Tree Nuts',
  eggs: 'Eggs',
  sesame: 'Sesame',
  mustard: 'Mustard',
  sulphites: 'Sulphites',
  fish: 'Fish',
  crustaceans: 'Crustaceans',
  celery: 'Celery',
  lupin: 'Lupin',
  molluscs: 'Molluscs',
};

export const NOVA_META: Readonly<
  Record<
    NOVAGroup,
    {
      title: string;
      summary: string;
      badgeBg: string;
      badgeText: string;
      borderColor: string;
      accentHex: string;
    }
  >
> = {
  1: {
    title: 'NOVA 1 · Whole / Minimally Processed',
    summary: 'Single or simple whole foods only cleaned, dried, pasteurised, or milled.',
    badgeBg: 'bg-emerald-50',
    badgeText: 'text-emerald-800',
    borderColor: 'border-emerald-200',
    accentHex: '#15803D',
  },
  2: {
    title: 'NOVA 2 · Kitchen Cooking Staple',
    summary: 'Oils, butter, ghee, salt, sugar, and single spices used to cook meals.',
    badgeBg: 'bg-lime-50',
    badgeText: 'text-lime-900',
    borderColor: 'border-lime-200',
    accentHex: '#4D7C0F',
  },
  3: {
    title: 'NOVA 3 · Simply Processed Food',
    summary: 'Whole foods preserved or cooked with simple salt, oil, sugar, or fermentation.',
    badgeBg: 'bg-amber-50',
    badgeText: 'text-amber-900',
    borderColor: 'border-amber-200',
    accentHex: '#B45309',
  },
  4: {
    title: 'NOVA 4 · Ultra-Processed',
    summary:
      'Factory recipe made with industrial additives, artificial or nature-identical flavours, emulsifiers, or thickeners.',
    badgeBg: 'bg-red-50',
    badgeText: 'text-red-900',
    borderColor: 'border-red-200',
    accentHex: '#B91C1C',
  },
};

export const CONCERN_META: Readonly<
  Record<ConcernLevel, { label: string; dotClass: string; badgeClass: string }>
> = {
  high: {
    label: 'High Concern',
    dotClass: 'bg-[#DC2626]',
    badgeClass: 'bg-red-50 text-red-900 border-red-200',
  },
  medium: {
    label: 'Moderate',
    dotClass: 'bg-[#D97706]',
    badgeClass: 'bg-amber-50 text-amber-900 border-amber-200',
  },
  unknown: {
    label: 'Unknown: no data yet',
    dotClass: 'bg-[#6B7280]',
    badgeClass: 'bg-slate-100 text-slate-800 border-slate-300',
  },
  low: {
    label: 'Low Concern',
    dotClass: 'bg-[#65A30D]',
    badgeClass: 'bg-lime-50 text-lime-900 border-lime-200',
  },
  none: {
    label: 'Generally Safe',
    dotClass: 'bg-[#16A34A]',
    badgeClass: 'bg-emerald-50 text-emerald-900 border-emerald-200',
  },
};

export const CONFIDENCE_META: Readonly<
  Record<ConfidenceTier, { label: string; badgeClass: string }>
> = {
  high: {
    label: 'High data confidence',
    badgeClass: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  },
  medium: {
    label: 'Medium data confidence',
    badgeClass: 'border-amber-200 bg-amber-50 text-amber-900',
  },
  low: {
    label: 'Low data confidence',
    badgeClass: 'border-red-200 bg-red-50 text-red-900',
  },
};

/** Reference daily intakes based on ICMR-NIN / FSSAI 2000 kcal adult benchmark */
export const RDA_2000_KCAL = {
  energy_kcal: 2000,
  fat_g: 67,
  saturated_fat_g: 22,
  sugars_g: 50,
  fiber_g: 30,
  proteins_g: 55,
  sodium_mg: 2000,
} as const;

export const EXAMPLE_LOOKUPS: ReadonlyArray<{
  barcode: string;
  label: string;
  category: string;
}> = [
  { barcode: '8901719134845', label: 'Glucose Biscuits', category: 'Biscuits' },
  { barcode: '8901058851298', label: 'Masala Noodles', category: 'Instant noodles' },
  { barcode: '8902579103057', label: 'Mango Fruit Drink', category: 'Beverage (ml)' },
  { barcode: '5000108478119', label: 'Rolled White Oats', category: 'Whole grain' },
];
