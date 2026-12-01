import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';

import { AppShell } from '@/components/layout/AppShell';
import { fetchHealth } from '@/lib/api';
import { AuditPage } from '@/pages/AuditPage';
import { HomePage } from '@/pages/HomePage';
import { NotFoundPage } from '@/pages/NotFoundPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export function App() {
  const [isWarmingBackend, setIsWarmingBackend] = useState(false);

  // Single cold-start wake-up ping on mount
  useEffect(() => {
    let active = true;
    const warmTimer = window.setTimeout(() => {
      if (active) setIsWarmingBackend(true);
    }, 600);

    fetchHealth()
      .catch(() => {
        // Silent best-effort wake-up
      })
      .finally(() => {
        window.clearTimeout(warmTimer);
        if (active) setIsWarmingBackend(false);
      });

    return () => {
      active = false;
      window.clearTimeout(warmTimer);
    };
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppShell isWarmingBackend={isWarmingBackend}>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/audit/manual" element={<AuditPage />} />
            <Route path="/audit/:barcode" element={<AuditPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AppShell>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
