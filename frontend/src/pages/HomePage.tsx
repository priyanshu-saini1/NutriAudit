import { Barcode, Camera, Globe, ImageUp, Search } from 'lucide-react';
import { useState } from 'react';

import { BarcodeCamera } from '@/components/scanner/BarcodeCamera';
import { BarcodeEntry } from '@/components/scanner/BarcodeEntry';
import { BarcodeUpload } from '@/components/scanner/BarcodeUpload';
import { ProductCard } from '@/components/search/ProductCard';
import { SearchBar } from '@/components/search/SearchBar';
import { useDebounce } from '@/hooks/useDebounce';
import { useSearch } from '@/hooks/useSearch';

type InputMode = 'search' | 'entry' | 'camera' | 'upload';

const INPUT_MODES: ReadonlyArray<{
  id: InputMode;
  label: string;
  Icon: typeof Search;
}> = [
  { id: 'search', label: 'Search Product', Icon: Search },
  { id: 'entry', label: 'Barcode Number', Icon: Barcode },
  { id: 'camera', label: 'Camera Scan', Icon: Camera },
  { id: 'upload', label: 'Upload Photo', Icon: ImageUp },
];

export function HomePage() {
  const [mode, setMode] = useState<InputMode>('search');
  const [query, setQuery] = useState('');
  const [liveSubmitQuery, setLiveSubmitQuery] = useState<string | null>(null);
  const [forceLiveQuery, setForceLiveQuery] = useState<string | null>(null);

  const debouncedQuery = useDebounce(query, 300);
  const trimmedActive = (liveSubmitQuery ?? debouncedQuery).trim();
  const isLive = liveSubmitQuery !== null && liveSubmitQuery === query.trim();
  const isForceLive = forceLiveQuery !== null && forceLiveQuery === query.trim();

  const searchQuery = useSearch({
    query: mode === 'search' ? trimmedActive : '',
    live: isLive,
    forceLive: isForceLive,
  });

  const handleQueryChange = (next: string) => {
    setQuery(next);
    setLiveSubmitQuery(null);
    setForceLiveQuery(null);
  };

  const handleExplicitSubmit = () => {
    const clean = query.trim();
    if (clean.length >= 2) {
      setLiveSubmitQuery(clean);
      setForceLiveQuery(null);
    }
  };

  const handleForceLive = () => {
    const clean = query.trim();
    if (clean.length >= 2) {
      setLiveSubmitQuery(clean);
      setForceLiveQuery(clean);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <section className="space-y-2 border-b border-[#E5E7EB] pb-5">
        <h1 className="text-2xl font-bold tracking-tight text-[#1A1A2E] sm:text-3xl">
          Inspect What Is Actually Inside Your Food
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed text-[#525B6B]">
          Look up real packaged food products to expose NOVA ultra-processing, hidden sugar
          aliases, INS/E-number additives, major allergens, and front-of-pack claims contradicted by
          the nutrition label.
        </p>
      </section>

      {/* Mode Switcher — strictly the 4 supported input flows */}
      <section className="rounded-md border border-[#E5E7EB] bg-white p-4 sm:p-5">
        <div
          role="tablist"
          aria-label="Product lookup input methods"
          className="mb-5 grid grid-cols-2 gap-2 sm:grid-cols-4"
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

        {mode === 'search' && (
          <SearchBar
            value={query}
            onChange={handleQueryChange}
            onSubmit={handleExplicitSubmit}
            isLoading={searchQuery.isFetching}
          />
        )}
        {mode === 'entry' && <BarcodeEntry />}
        {mode === 'camera' && <BarcodeCamera />}
        {mode === 'upload' && <BarcodeUpload />}
      </section>

      {/* Search Results */}
      {mode === 'search' && trimmedActive.length >= 2 && (
        <section aria-live="polite" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#525B6B]">
              {searchQuery.isFetching
                ? 'Searching product records…'
                : `${searchQuery.data?.total ?? 0} auditable products matched`}
            </h2>

            <button
              type="button"
              onClick={handleForceLive}
              disabled={searchQuery.isFetching || query.trim().length < 2}
              className="inline-flex items-center gap-1.5 rounded border border-[#D1D5DB] bg-white px-2.5 py-1 text-xs font-medium text-[#1A1A2E] hover:border-[#1A1A2E] disabled:opacity-50"
            >
              <Globe className="h-3.5 w-3.5" aria-hidden="true" />
              Search Live Open Food Facts
            </button>
          </div>

          {searchQuery.isError && (
            <div
              role="alert"
              className="rounded-md border border-red-200 bg-red-50 p-4 text-xs text-red-800"
            >
              {searchQuery.error instanceof Error
                ? searchQuery.error.message
                : 'Search failed. Check backend connectivity.'}
            </div>
          )}

          {searchQuery.data && searchQuery.data.results.length === 0 && !searchQuery.isFetching && (
            <div className="rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-5 text-sm text-[#525B6B]">
              <p className="font-medium text-[#1A1A2E]">
                No local cached products matched &ldquo;{trimmedActive}&rdquo;.
              </p>
              <p className="mt-1 text-xs">
                {isLive
                  ? 'Open Food Facts India also returned no matching products with ingredient data. Try searching the brand name alone or scan the barcode directly.'
                  : 'Press Enter, click Search, or click "Search Live Open Food Facts" to query live records.'}
              </p>
            </div>
          )}

          {searchQuery.data && searchQuery.data.results.length > 0 && (
            <div className="space-y-2">
              {searchQuery.data.results.map((product) => (
                <ProductCard key={product.barcode} product={product} />
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
