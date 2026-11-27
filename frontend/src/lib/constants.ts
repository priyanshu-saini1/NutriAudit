import type { ConcernLevel, NOVAGroup } from '@/types/audit';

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
    title: 'NOVA 1 · Unprocessed / Minimally Processed',
    summary: 'Whole foods altered only by drying, grinding, boiling, or pasteurization.',
    badgeBg: 'bg-emerald-50',
    badgeText: 'text-emerald-800',
    borderColor: 'border-emerald-200',
    accentHex: '#22C55E',
  },
  2: {
    title: 'NOVA 2 · Culinary Ingredient',
    summary: 'Oils, fats, salt, sugar, and single spices pressed or refined for cooking.',
    badgeBg: 'bg-lime-50',
    badgeText: 'text-lime-800',
    borderColor: 'border-lime-200',
    accentHex: '#84CC16',
  },
  3: {
    title: 'NOVA 3 · Processed Food',
    summary: 'Whole foods combined with culinary ingredients (salt, oil, sugar) for preservation.',
    badgeBg: 'bg-amber-50',
    badgeText: 'text-amber-800',
    borderColor: 'border-amber-200',
    accentHex: '#F59E0B',
  },
  4: {
    title: 'NOVA 4 · Ultra-Processed Formulation',
    summary: 'Contains industrial additives, flavourings, isolates, or cosmetic texturizers.',
    badgeBg: 'bg-red-50',
    badgeText: 'text-red-800',
    borderColor: 'border-red-200',
    accentHex: '#EF4444',
  },
};

export const CONCERN_META: Readonly<
  Record<ConcernLevel, { label: string; dotClass: string; badgeClass: string }>
> = {
  high: {
    label: 'High Concern',
    dotClass: 'bg-[#EF4444]',
    badgeClass: 'bg-red-50 text-red-800 border-red-200',
  },
  medium: {
    label: 'Moderate',
    dotClass: 'bg-[#F59E0B]',
    badgeClass: 'bg-amber-50 text-amber-800 border-amber-200',
  },
  low: {
    label: 'Low Concern',
    dotClass: 'bg-[#84CC16]',
    badgeClass: 'bg-lime-50 text-lime-800 border-lime-200',
  },
  none: {
    label: 'Safe',
    dotClass: 'bg-[#22C55E]',
    badgeClass: 'bg-emerald-50 text-emerald-800 border-emerald-200',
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
