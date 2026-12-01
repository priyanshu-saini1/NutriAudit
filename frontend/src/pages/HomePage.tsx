import { Barcode, Camera, Clock, FileEdit, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { BarcodeCamera } from '@/components/scanner/BarcodeCamera';
import { BarcodeEntry } from '@/components/scanner/BarcodeEntry';
import { ManualAuditModal } from '@/components/scanner/ManualAuditModal';
import { EXAMPLE_LOOKUPS } from '@/lib/constants';
import { getRecentScans } from '@/lib/recentScans';

type InputMode = 'entry' | 'camera';

const INPUT_MODES: ReadonlyArray<{
  id: InputMode;
  label: string;
  Icon: typeof Barcode;
}> = [
  { id: 'entry', label: 'Enter Code', Icon: Barcode },
  { id: 'camera', label: 'Scan Camera', Icon: Camera },
];

const AUDIT_CHECKS: ReadonlyArray<{
  step: string;
  title: string;
  detail: string;
}> = [
  {
    step: '01',
    title: 'How Heavily Processed Is It?',
    detail: 'Flags kitchen staples vs. factory-made foods using industrial flavours or thickeners.',
  },
  {
    step: '02',
    title: 'Sugars in Plain Teaspoons',
    detail: 'Shows both regular sugar and less-obvious sugar syrups in ingredient order.',
  },
  {
    step: '03',
    title: 'Food Additives Explained Simply',
    detail: 'Translates INS & E-numbers into plain words, what they do, and concern level.',
  },
  {
    step: '04',
    title: 'Allergens & Dietary Symbol Check',
    detail: 'Separates direct allergens from facility traces and flags when to verify the pack dot.',
  },
  {
    step: '05',
    title: 'Front-of-Pack Claims Tested',
    detail: 'Checks pack promises like “Sugar Free” or “Whole Grain” directly against the label.',
  },
];

export function HomePage() {
  const [mode, setMode] = useState<InputMode>('entry');
  const [manualOpen, setManualOpen] = useState(false);
  const [recentScans] = useState(() => getRecentScans());

  return (
    <div className="space-y-7">
      <div className="border-b border-[#E5E7EB] pb-6">
        <h1 className="font-display max-w-4xl text-balance text-[32px] font-bold leading-[1.1] tracking-tight text-[#282B42] sm:text-[46px] lg:text-[54px] lg:leading-[1.06]">
          Check What Is Actually Inside Your Food
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-relaxed text-[#475063]">
          Standing in the store aisle? Scan or enter any packaged food barcode to get a quick
          plain-English answer on sugar teaspoons, salt, saturated fat, additives, allergens, and
          whether pack claims hold up.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-12 lg:items-start lg:gap-6">
        {/* Left: Mode Switcher + Barcode Lookup + Examples + Recent Scans */}
        <section
          aria-label="Barcode lookup"
          className="space-y-5 rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-6 lg:col-span-7"
        >
          <div
            role="tablist"
            aria-label="Product lookup input methods"
            className="grid grid-cols-2 gap-2.5"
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
                  className={`flex min-h-[44px] items-center justify-center gap-2 rounded-md border px-3 py-2.5 text-sm font-semibold transition-colors ${
                    active
                      ? 'border-[#282B42] bg-[#282B42] text-white'
                      : 'border-[#D1D5DB] bg-[#F8F9FA] text-[#475063] hover:border-[#282B42] hover:text-[#282B42]'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span className="whitespace-nowrap">{label}</span>
                </button>
              );
            })}
          </div>

          <div role="tabpanel" aria-label={mode === 'entry' ? 'Enter Code' : 'Scan Camera'}>
            {mode === 'entry' ? <BarcodeEntry /> : <BarcodeCamera />}
          </div>

          {/* Direct fallback to manual ingredient entry */}
          <div className="border-t border-[#E5E7EB] pt-4">
            <button
              type="button"
              onClick={() => setManualOpen(true)}
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-md border border-[#D1D5DB] bg-[#F8F9FA] px-4 py-2 text-sm font-semibold text-[#282B42] transition-colors hover:border-[#282B42] hover:bg-white sm:w-auto"
            >
              <FileEdit className="h-4 w-4 shrink-0" aria-hidden="true" />
              No barcode? Enter ingredients manually
            </button>
          </div>

          {/* Tappable example products */}
          <div className="border-t border-[#E5E7EB] pt-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#475063]">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Try a sample food check
            </p>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {EXAMPLE_LOOKUPS.map((ex) => (
                <Link
                  key={ex.barcode}
                  to={`/audit/${ex.barcode}`}
                  className="inline-flex min-h-[44px] items-center gap-2 rounded-md border border-[#E5E7EB] bg-[#F8F9FA] px-3 py-2 text-sm font-medium text-[#282B42] transition-colors hover:border-[#282B42] hover:bg-white"
                >
                  <span>{ex.label}</span>
                  <span className="rounded bg-white px-1.5 py-0.5 text-xs text-[#475063]">
                    {ex.category}
                  </span>
                </Link>
              ))}
            </div>
          </div>

          {/* Recent local scans */}
          {recentScans.length > 0 && (
            <div className="border-t border-[#E5E7EB] pt-4">
              <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#475063]">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                Your recent checks
              </p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {recentScans.map((scan) => (
                  <Link
                    key={scan.barcode}
                    to={`/audit/${scan.barcode}`}
                    className="inline-flex min-h-[44px] items-center gap-2 rounded-md border border-[#E5E7EB] bg-white px-3 py-2 text-sm font-medium text-[#282B42] transition-colors hover:border-[#282B42]"
                  >
                    <span className="max-w-[180px] truncate">{scan.productName}</span>
                    <span className="font-mono text-xs text-[#475063]">{scan.barcode}</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </section>

        {/* Right: Clear 5-Check Overview */}
        <section
          aria-label="What this app checks"
          className="rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-4 sm:p-6 lg:col-span-5"
        >
          <h2 className="font-display text-lg font-bold tracking-tight text-[#282B42]">
            5 Quick Checks on Every Food Pack
          </h2>

          <ol className="mt-4 divide-y divide-[#E5E7EB]">
            {AUDIT_CHECKS.map((item) => (
              <li key={item.step} className="flex gap-3 py-3 first:pt-0 last:pb-0">
                <span className="font-mono pt-0.5 text-xs font-bold text-[#475063]">
                  {item.step}
                </span>
                <div>
                  <h3 className="text-base font-semibold text-[#282B42] sm:text-sm">
                    {item.title}
                  </h3>
                  <p className="mt-0.5 text-sm leading-relaxed text-[#475063]">{item.detail}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>

      <ManualAuditModal open={manualOpen} onClose={() => setManualOpen(false)} />
    </div>
  );
}
