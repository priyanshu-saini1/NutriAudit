import { AlertCircle, Barcode } from 'lucide-react';
import { type FormEvent, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { isValidGtinCheckDigit } from '@/lib/barcodeChecksum';
import { BARCODE_PATTERN } from '@/lib/constants';

export function BarcodeEntry() {
  const navigate = useNavigate();
  const [code, setCode] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);

  const cleanedDigits = code.replace(/\s+/g, '');
  const looksInvalidChecksum =
    BARCODE_PATTERN.test(cleanedDigits) &&
    (cleanedDigits.length === 8 ||
      cleanedDigits.length === 12 ||
      cleanedDigits.length === 13 ||
      cleanedDigits.length === 14) &&
    !isValidGtinCheckDigit(cleanedDigits);

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!BARCODE_PATTERN.test(cleanedDigits)) {
      setValidationError(
        'Enter 8 to 14 numbers printed under the barcode on the packet (for example 8901719134845).',
      );
      return;
    }
    setValidationError(null);
    navigate(`/audit/${cleanedDigits}`);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3" noValidate>
      <div>
        <label
          htmlFor="manual-barcode-input"
          className="mb-1.5 block text-xs font-bold uppercase tracking-wide text-[#475063]"
        >
          Barcode Number on Pack
        </label>
        <div className="flex flex-col gap-2.5 sm:flex-row">
          <div className="relative flex-1">
            <Barcode
              className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475063]"
              aria-hidden="true"
            />
            <input
              id="manual-barcode-input"
              type="text"
              inputMode="numeric"
              autoComplete="off"
              value={code}
              onChange={(e) => {
                setCode(e.target.value.replace(/[^\d\s]/g, ''));
                if (validationError) setValidationError(null);
              }}
              placeholder="e.g. 8901058851298"
              className="min-h-[44px] w-full rounded-md border border-[#D1D5DB] bg-white pl-10 pr-3 font-mono text-base tabular-nums text-[#282B42] placeholder:text-[#9CA3AF] focus:border-[#282B42] focus:outline-none focus:ring-2 focus:ring-[#282B42]/10 sm:text-sm"
            />
          </div>
          <button
            type="submit"
            className="inline-flex min-h-[44px] items-center justify-center rounded-md bg-[#282B42] px-5 text-sm font-semibold text-white transition-colors hover:bg-[#363A59]"
          >
            Check Product
          </button>
        </div>

        {looksInvalidChecksum && !validationError && (
          <div className="mt-2 flex items-start gap-2 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              Notice: that check digit looks unusual for a standard barcode — double-check for a
              typo, or press Check Product anyway.
            </span>
          </div>
        )}

        {validationError && (
          <p role="alert" className="mt-2 text-sm font-medium text-[#DC2626]">
            {validationError}
          </p>
        )}
      </div>
    </form>
  );
}
