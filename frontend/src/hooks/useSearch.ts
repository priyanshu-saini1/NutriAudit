import { useQuery } from '@tanstack/react-query';

import { searchProducts } from '@/lib/api';

interface UseSearchOptions {
  query: string;
  page?: number;
  live?: boolean;
  forceLive?: boolean;
}

export function useSearch({ query, page = 1, live = false, forceLive = false }: UseSearchOptions) {
  const trimmed = query.trim();

  return useQuery({
    queryKey: ['search', trimmed, page, live, forceLive],
    queryFn: () => searchProducts({ query: trimmed, page, live, forceLive }),
    enabled: trimmed.length >= 2,
    staleTime: 60_000,
    retry: 1,
  });
}
