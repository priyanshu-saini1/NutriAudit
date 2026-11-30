import type { ReactNode } from 'react';

import { Header } from '@/components/layout/Header';

type AppShellProps = {
  children: ReactNode;
  isWarmingBackend?: boolean;
};

export function AppShell({ children, isWarmingBackend = false }: AppShellProps) {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#282B42]">
      <Header isWarmingBackend={isWarmingBackend} />
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 py-6 sm:px-6 sm:py-8">
        {children}
      </main>
      <footer className="border-t border-[#E5E7EB] bg-[#F8F9FA]">
        <div className="mx-auto flex max-w-5xl flex-col gap-2 px-4 py-4 text-xs text-[#525B6B] sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>
            Product records from{' '}
            <a
              href="https://in.openfoodfacts.org"
              target="_blank"
              rel="noreferrer"
              className="underline decoration-[#D1D5DB] underline-offset-2 hover:text-[#282B42]"
            >
              Open Food Facts India
            </a>{' '}
            (ODbL). Thresholds aligned with FSSAI &amp; EU FIC 1169/2011.
          </p>
          <p className="font-mono text-[11px]">
            Camera barcode scans decoded locally on-device.
          </p>
        </div>
      </footer>
    </div>
  );
}
