import { FileEdit, Loader2, X } from 'lucide-react';
import { type FormEvent, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError, runManualAudit } from '@/lib/api';
import type { AuditResult } from '@/types/audit';

type ManualAuditModalProps = {
  open: boolean;
  onClose: () => void;
  initialBarcode?: string;
  initialProductName?: string;
  initialIngredients?: string;
  onSuccess?: (result: AuditResult) => void;
};

type InnerFormProps = Omit<ManualAuditModalProps, 'open'>;

function ManualAuditModalInner({
  onClose,
  initialBarcode,
  initialProductName = '',
  initialIngredients = '',
  onSuccess,
}: InnerFormProps) {
  const navigate = useNavigate();
  const [productName, setProductName] = useState(initialProductName || 'Packaged Food Check');
  const [ingredientsText, setIngredientsText] = useState(initialIngredients);
  const [isBeverage, setIsBeverage] = useState(false);
  const [servingSize, setServingSize] = useState('');
  const [sugarsG, setSugarsG] = useState('');
  const [satFatG, setSatFatG] = useState('');
  const [sodiumMg, setSodiumMg] = useState('');
  const [energyKcal, setEnergyKcal] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  const parseNum = (val: string): number | null => {
    const trimmed = val.trim();
    if (!trimmed) return null;
    const n = Number(trimmed);
    return Number.isFinite(n) && n >= 0 ? n : null;
  };

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const cleanedIngredients = ingredientsText.trim();
    const hasMacro =
      parseNum(sugarsG) !== null ||
      parseNum(satFatG) !== null ||
      parseNum(sodiumMg) !== null ||
      parseNum(energyKcal) !== null;

    if (cleanedIngredients.length < 2 && !hasMacro) {
      setError('Please copy in the ingredients list or enter at least one nutrition value.');
      return;
    }

    setError(null);
    setSubmitting(true);
    try {
      const result = await runManualAudit({
        product_name: productName.trim() || 'Custom Product',
        ingredients_text: cleanedIngredients || null,
        is_beverage: isBeverage,
        serving_size: servingSize.trim() || null,
        sugars_g: parseNum(sugarsG),
        saturated_fat_g: parseNum(satFatG),
        sodium_mg: parseNum(sodiumMg),
        energy_kcal: parseNum(energyKcal),
      });
      onClose();
      if (onSuccess) {
        onSuccess(result);
      } else {
        navigate('/audit/manual', { state: { manualAudit: result } });
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError('Could not run manual check right now. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="manual-audit-title"
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 p-0 sm:items-center sm:p-4"
    >
      <div className="max-h-[92vh] w-full overflow-y-auto rounded-t-xl border border-[#E5E7EB] bg-white p-5 shadow-2xl sm:max-w-lg sm:rounded-lg sm:p-6">
        <div className="flex items-start justify-between gap-3 border-b border-[#E5E7EB] pb-3">
          <div className="flex items-center gap-2">
            <FileEdit className="h-5 w-5 text-[#282B42]" aria-hidden="true" />
            <h2 id="manual-audit-title" className="font-display text-lg font-bold text-[#282B42]">
              Check Ingredients Manually
            </h2>
          </div>
          <button
            type="button"
            aria-label="Close manual entry dialog"
            onClick={onClose}
            className="inline-flex min-h-[44px] min-w-[44px] -mr-2 -mt-2 items-center justify-center rounded-md text-[#475063] hover:bg-[#F3F4F6] hover:text-[#282B42]"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <p className="mt-3 text-base text-[#475063] sm:text-sm">
          {initialBarcode
            ? `Code ${initialBarcode} wasn't complete on the database. Paste or type the back-of-pack ingredients below for an instant check.`
            : 'Type or paste the ingredients from any packet to spot hidden sugars, additives, allergens, and ultra-processing.'}
        </p>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="manual-name" className="mb-1 block text-sm font-semibold text-[#282B42]">
              Product name (optional)
            </label>
            <input
              id="manual-name"
              type="text"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="e.g. Chocolate Cream Biscuits"
              className="min-h-[44px] w-full rounded-md border border-[#D1D5DB] px-3 py-2 text-base text-[#282B42] focus:border-[#282B42] focus:outline-none sm:text-sm"
            />
          </div>

          <div>
            <label
              htmlFor="manual-ingredients"
              className="mb-1 block text-sm font-semibold text-[#282B42]"
            >
              Ingredients list from pack
            </label>
            <textarea
              id="manual-ingredients"
              rows={4}
              value={ingredientsText}
              onChange={(e) => setIngredientsText(e.target.value)}
              placeholder="e.g. Wheat flour, sugar, palm oil, raising agents (500(ii), 503(ii)), emulsifier (322)..."
              className="w-full rounded-md border border-[#D1D5DB] px-3 py-2 text-base text-[#282B42] focus:border-[#282B42] focus:outline-none sm:text-sm"
            />
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <label className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 text-sm font-medium text-[#282B42]">
              <input
                type="checkbox"
                checked={isBeverage}
                onChange={(e) => setIsBeverage(e.target.checked)}
                className="h-4 w-4 rounded border-[#D1D5DB]"
              />
              This is a drink / liquid milk (use 100ml rules)
            </label>
          </div>

          <details className="rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-3">
            <summary className="min-h-[36px] cursor-pointer text-sm font-semibold text-[#282B42]">
              Optional: Add nutrition facts (per 100g / 100ml)
            </summary>
            <div className="mt-3 grid grid-cols-2 gap-3">
              <div>
                <label
                  htmlFor="manual-serving"
                  className="mb-1 block text-xs font-medium text-[#475063]"
                >
                  Serving size (e.g. 30g, 200ml)
                </label>
                <input
                  id="manual-serving"
                  type="text"
                  value={servingSize}
                  onChange={(e) => setServingSize(e.target.value)}
                  placeholder="30g"
                  className="min-h-[44px] w-full rounded border border-[#D1D5DB] bg-white px-2.5 text-sm"
                />
              </div>
              <div>
                <label
                  htmlFor="manual-kcal"
                  className="mb-1 block text-xs font-medium text-[#475063]"
                >
                  Calories (kcal)
                </label>
                <input
                  id="manual-kcal"
                  type="number"
                  step="0.1"
                  min="0"
                  value={energyKcal}
                  onChange={(e) => setEnergyKcal(e.target.value)}
                  placeholder="450"
                  className="min-h-[44px] w-full rounded border border-[#D1D5DB] bg-white px-2.5 text-sm"
                />
              </div>
              <div>
                <label
                  htmlFor="manual-sugars"
                  className="mb-1 block text-xs font-medium text-[#475063]"
                >
                  Total sugars (g)
                </label>
                <input
                  id="manual-sugars"
                  type="number"
                  step="0.1"
                  min="0"
                  value={sugarsG}
                  onChange={(e) => setSugarsG(e.target.value)}
                  placeholder="24"
                  className="min-h-[44px] w-full rounded border border-[#D1D5DB] bg-white px-2.5 text-sm"
                />
              </div>
              <div>
                <label
                  htmlFor="manual-satfat"
                  className="mb-1 block text-xs font-medium text-[#475063]"
                >
                  Saturated fat (g)
                </label>
                <input
                  id="manual-satfat"
                  type="number"
                  step="0.1"
                  min="0"
                  value={satFatG}
                  onChange={(e) => setSatFatG(e.target.value)}
                  placeholder="6.5"
                  className="min-h-[44px] w-full rounded border border-[#D1D5DB] bg-white px-2.5 text-sm"
                />
              </div>
              <div className="col-span-2">
                <label
                  htmlFor="manual-sodium"
                  className="mb-1 block text-xs font-medium text-[#475063]"
                >
                  Sodium (mg per 100g/ml)
                </label>
                <input
                  id="manual-sodium"
                  type="number"
                  step="1"
                  min="0"
                  value={sodiumMg}
                  onChange={(e) => setSodiumMg(e.target.value)}
                  placeholder="320"
                  className="min-h-[44px] w-full rounded border border-[#D1D5DB] bg-white px-2.5 text-sm"
                />
              </div>
            </div>
          </details>

          {error && (
            <p role="alert" className="text-sm font-medium text-[#DC2626]">
              {error}
            </p>
          )}

          <div className="flex flex-col-reverse gap-2 pt-2 sm:flex-row sm:justify-end">
            <button
              type="button"
              onClick={onClose}
              className="inline-flex min-h-[44px] items-center justify-center rounded-md border border-[#D1D5DB] px-4 py-2 text-sm font-semibold text-[#475063] hover:bg-[#F8F9FA]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md bg-[#282B42] px-5 py-2 text-sm font-semibold text-white hover:bg-[#363A59] disabled:opacity-60"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Checking…
                </>
              ) : (
                'Analyze Ingredients'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export function ManualAuditModal({ open, ...rest }: ManualAuditModalProps) {
  if (!open) return null;
  return (
    <ManualAuditModalInner
      key={`${rest.initialBarcode ?? 'custom'}-${rest.initialProductName ?? ''}`}
      {...rest}
    />
  );
}
