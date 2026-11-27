import { Loader2, Search, X } from 'lucide-react';
import type { FormEvent } from 'react';

type SearchBarProps = {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  isLoading?: boolean;
};

export function SearchBar({ value, onChange, onSubmit, isLoading = false }: SearchBarProps) {
  const handleFormSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (value.trim().length >= 2) {
      onSubmit();
    }
  };

  return (
    <form onSubmit={handleFormSubmit} className="w-full" role="search">
      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#6B7280]"
            aria-hidden="true"
          />
          <input
            type="search"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Search packaged food or brand (e.g. Maggi, Britannia, Amul)"
            aria-label="Product name or brand"
            minLength={2}
            maxLength={100}
            className="h-11 w-full rounded-md border border-[#D1D5DB] bg-white pl-10 pr-10 text-sm text-[#1A1A2E] placeholder:text-[#9CA3AF] focus:border-[#1A1A2E] focus:outline-none focus:ring-2 focus:ring-[#1A1A2E]/10"
          />
          {value.length > 0 && (
            <button
              type="button"
              onClick={() => onChange('')}
              aria-label="Clear search query"
              className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-[#6B7280] hover:bg-[#F3F4F6] hover:text-[#1A1A2E]"
            >
              {isLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <X className="h-4 w-4" aria-hidden="true" />
              )}
            </button>
          )}
        </div>
        <button
          type="submit"
          disabled={value.trim().length < 2 || isLoading}
          className="inline-flex h-11 items-center justify-center rounded-md bg-[#1A1A2E] px-5 text-sm font-medium text-white transition-colors hover:bg-[#2A2A48] disabled:cursor-not-allowed disabled:bg-[#9CA3AF]"
        >
          Search
        </button>
      </div>
      <p className="mt-2 text-xs text-[#525B6B]">
        Typing searches cached products locally in &lt;20ms. Submitting checks Open Food Facts
        India when fewer than 5 local matches exist.
      </p>
    </form>
  );
}
