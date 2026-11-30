import { Barcode, Camera } from 'lucide-react';
import { useState } from 'react';

import { BarcodeCamera } from '@/components/scanner/BarcodeCamera';
import { BarcodeEntry } from '@/components/scanner/BarcodeEntry';

type InputMode = 'entry' | 'camera';

const INPUT_MODES: ReadonlyArray<{
  id: InputMode;
  label: string;
  Icon: typeof Barcode;
}> = [
  { id: 'entry', label: 'Barcode Number', Icon: Barcode },
  { id: 'camera', label: 'Camera Scan', Icon: Camera },
];

export function HomePage() {
  const [mode, setMode] = useState<InputMode>('entry');

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <section className="space-y-2 border-b border-[#E5E7EB] pb-5">
        <h1 className="text-2xl font-bold tracking-tight text-[#1A1A2E] sm:text-3xl">
          Inspect What Is Actually Inside Your Food
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed text-[#525B6B]">
          Enter or scan a packaged food barcode to expose NOVA ultra-processing, hidden sugar
          aliases, INS/E-number additives, major allergens, and front-of-pack claims contradicted by
          the nutrition label.
        </p>
      </section>

      {/* Mode Switcher — Barcode Number & Camera Scan */}
      <section className="rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5">
        <div
          role="tablist"
          aria-label="Product lookup input methods"
          className="mb-5 grid grid-cols-2 gap-2"
        >
          {INPUT_MODES.map(({ id, label, Icon }) => {
            const active = mode === id;
            return (
              <button
                key={id}
                role="tab"
                type="button"
                aria-selected={active}
                onClick={() => setMode(id)}
                className={`flex items-center justify-center gap-2 rounded-md border px-3 py-2.5 text-xs font-semibold transition-colors ${
                  active
                    ? 'border-[#1A1A2E] bg-[#1A1A2E] text-white'
                    : 'border-[#E5E7EB] bg-[#F8F9FA] text-[#525B6B] hover:border-[#D1D5DB] hover:text-[#1A1A2E]'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span className="truncate">{label}</span>
              </button>
            );
          })}
        </div>

        {mode === 'entry' && <BarcodeEntry />}
        {mode === 'camera' && <BarcodeCamera />}
      </section>
    </div>
  );
}
