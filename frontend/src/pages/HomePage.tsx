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

const AUDIT_CHECKS: ReadonlyArray<{
  step: string;
  title: string;
  detail: string;
}> = [
  {
    step: '01',
    title: 'NOVA 1–4 Processing Tier',
    detail: 'Classifier trained across packaged formulations to flag industrial ultra-processing.',
  },
  {
    step: '02',
    title: 'Hidden Sugar & Sweetener Aliases',
    detail: 'Detects maltodextrin, liquid glucose, invert syrup, and HFSS sugar thresholds.',
  },
  {
    step: '03',
    title: 'INS / E-Number Chemical Additives',
    detail: 'Scores colours, emulsifiers, thickeners, and preservatives by safety concern.',
  },
  {
    step: '04',
    title: 'Allergens & FSSAI Dietary Mark',
    detail: 'Scans 14 priority allergens plus animal-derived and ambiguous E-number cues.',
  },
  {
    step: '05',
    title: 'Front-of-Pack Claim Audit',
    detail: 'Checks claims like “Sugar Free” or “Zero Fat” directly against declared macros.',
  },
];

export function HomePage() {
  const [mode, setMode] = useState<InputMode>('entry');

  return (
    <div className="space-y-7">
      <div className="border-b border-[#E5E7EB] pb-6">
        <h1 className="font-display max-w-4xl text-balance text-[36px] font-bold leading-[1.08] tracking-tight text-[#282B42] sm:text-[46px] lg:text-[56px] lg:leading-[1.05]">
          Inspect What Is Actually Inside Your Food
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#525B6B] sm:text-base">
          Enter or scan a packaged food barcode to expose NOVA ultra-processing, hidden sugar
          aliases, INS/E-number additives, major allergens, and front-of-pack claims contradicted by
          the nutrition label.
        </p>
      </div>

      <div className="grid gap-9 lg:grid-cols-12 lg:items-start lg:gap-6">
        {/* Mode Switcher — Barcode Number & Camera Scan */}
        <section
          aria-label="Barcode lookup"
          className="rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-6 lg:col-span-7"
        >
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
                      ? 'border-[#282B42] bg-[#282B42] text-white'
                      : 'border-[#E5E7EB] bg-[#F8F9FA] text-[#525B6B] hover:border-[#D1D5DB] hover:text-[#282B42]'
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

        {/* Complementary inspection ledger — balanced right rail */}
        <aside
          aria-label="Audit checks performed"
          className="rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-5 lg:col-span-5"
        >
          <h2 className="font-display text-sm font-bold tracking-tight text-[#282B42]">
            Five Forensic Label Checks Per Barcode
          </h2>
          <ol className="mt-3.5 divide-y divide-[#E5E7EB]">
            {AUDIT_CHECKS.map((item) => (
              <li key={item.step} className="flex items-start gap-3 py-2.5 first:pt-0 last:pb-0">
                <span className="mt-0.5 shrink-0 font-mono text-[11px] font-bold text-[#6B7280]">
                  {item.step}
                </span>
                <div>
                  <p className="text-xs font-semibold text-[#282B42]">{item.title}</p>
                  <p className="mt-0.5 text-xs leading-snug text-[#525B6B]">{item.detail}</p>
                </div>
              </li>
            ))}
          </ol>
        </aside>
      </div>
    </div>
  );
}
