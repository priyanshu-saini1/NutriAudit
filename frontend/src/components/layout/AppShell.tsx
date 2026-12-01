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
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 py-5 sm:px-6 sm:py-8">
        {children}
      </main>
      <footer className="border-t border-[#E5E7EB] bg-[#F8F9FA]">
        <div className="mx-auto flex max-w-5xl flex-col gap-2 px-4 py-4 text-sm text-[#475063] sm:flex-row sm:items-center sm:justify-between sm:px-6 sm:text-xs">
          <p className="text-sm sm:text-xs">
            Pack info from{' '}
            <a
              href="https://in.openfoodfacts.org"
              target="_blank"
              rel="noreferrer"
              className="font-medium underline decoration-[#9CA3AF] underline-offset-2 hover:text-[#282B42]"
            >
              Open Food Facts India
            </a>{' '}
            (ODbL). Thresholds follow FSSAI, ICMR-NIN &amp; EU FIC 1169/2011. Informational label
            check only — not personal medical advice.
          </p>
          <p className="font-mono text-xs text-[#475063]">
            Camera scans stay 100% on your device.
          </p>
        </div>
      </footer>
    </div>
  );
}
