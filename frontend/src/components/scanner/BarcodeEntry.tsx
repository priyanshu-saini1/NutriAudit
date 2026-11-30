import { Barcode } from 'lucide-react';
import { type FormEvent, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { BARCODE_PATTERN } from '@/lib/constants';

export function BarcodeEntry() {
  const navigate = useNavigate();
  const [code, setCode] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const cleaned = code.replace(/\s+/g, '');
    if (!BARCODE_PATTERN.test(cleaned)) {
      setValidationError('Enter a valid 8–14 digit EAN-13, EAN-8, or UPC numeric barcode.');
      return;
    }
    setValidationError(null);
    navigate(`/audit/${cleaned}`);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3" noValidate>
      <div>
        <label
          htmlFor="manual-barcode-input"
          className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-[#525B6B]"
        >
          EAN / UPC Barcode Number
        </label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Barcode
              className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#6B7280]"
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
              placeholder="8901058000290"
              aria-describedby="barcode-entry-help"
              className="h-11 w-full rounded-md border border-[#D1D5DB] bg-white pl-10 pr-3 font-mono text-sm tabular-nums text-[#282B42] placeholder:text-[#9CA3AF] focus:border-[#282B42] focus:outline-none focus:ring-2 focus:ring-[#282B42]/10"
            />
          </div>
          <button
            type="submit"
            className="inline-flex h-11 items-center justify-center rounded-md bg-[#282B42] px-5 text-sm font-medium text-white transition-colors hover:bg-[#363A59]"
          >
            Audit Barcode
          </button>
        </div>
        <p id="barcode-entry-help" className="mt-2 text-xs text-[#525B6B]">
          Looks up local catalog first, then Open Food Facts India (falls back to global OFF for
          non-890 imports).
        </p>
        {validationError && (
          <p role="alert" className="mt-2 text-xs font-medium text-[#EF4444]">
            {validationError}
          </p>
        )}
      </div>
    </form>
  );
}
