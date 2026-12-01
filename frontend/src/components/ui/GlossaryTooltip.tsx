import { HelpCircle, X } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';

import glossaryData from '@/data/glossary.json';

export type GlossaryTermKey = keyof typeof glossaryData;

type GlossaryTooltipProps = {
  termKey: GlossaryTermKey;
  label?: string;
};

export function GlossaryTooltip({ termKey, label }: GlossaryTooltipProps) {
  const entry = glossaryData[termKey];
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const dialogId = useId();

  useEffect(() => {
    if (!open) return undefined;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false);
      }
    };
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('keydown', handleKey);
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('keydown', handleKey);
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [open]);

  if (!entry) return null;

  return (
    <div ref={containerRef} className="relative inline-flex items-center">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={open ? dialogId : undefined}
        aria-label={`What is ${entry.title}?`}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-1 rounded-md px-1.5 text-xs font-medium text-[#475063] transition-colors hover:bg-[#F3F4F6] hover:text-[#282B42] focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[#282B42]"
      >
        <HelpCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
        {label && <span>{label}</span>}
      </button>

      {open && (
        <div
          id={dialogId}
          role="dialog"
          aria-label={entry.title}
          className="fixed inset-x-4 bottom-4 z-50 rounded-lg border border-[#D1D5DB] bg-white p-4 text-left shadow-xl sm:absolute sm:inset-auto sm:left-0 sm:top-full sm:mt-1 sm:w-80"
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <h4 className="font-display text-sm font-bold text-[#282B42]">{entry.title}</h4>
              <p className="mt-0.5 text-sm font-medium text-[#282B42]">{entry.short}</p>
            </div>
            <button
              type="button"
              aria-label={`Close ${entry.title} explanation`}
              onClick={() => setOpen(false)}
              className="inline-flex min-h-[44px] min-w-[44px] -mr-2 -mt-2 items-center justify-center rounded-md text-[#525B6B] hover:bg-[#F3F4F6] hover:text-[#282B42]"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
          <p className="mt-2 text-sm leading-relaxed text-[#475063]">{entry.body}</p>
          <p className="mt-2.5 border-t border-[#E5E7EB] pt-2 text-xs text-[#525B6B]">
            Source: {entry.source}
          </p>
        </div>
      )}
    </div>
  );
}
