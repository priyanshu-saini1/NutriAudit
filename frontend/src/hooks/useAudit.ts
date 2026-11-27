import { useQuery } from '@tanstack/react-query';

import { runProductAudit } from '@/lib/api';
import { BARCODE_PATTERN } from '@/lib/constants';

export function useAudit(barcode: string) {
  return useQuery({
    queryKey: ['audit', barcode],
    queryFn: () => runProductAudit(barcode),
    enabled: BARCODE_PATTERN.test(barcode),
    staleTime: 10 * 60 * 1000,
    refetchOnWindowFocus: false,
    retry: (failureCount, error) => {
      // Never retry 404 or 422 responses
      if (error && typeof error === 'object' && 'status' in error) {
        const status = (error as { status: number }).status;
        if (status === 404 || status === 422) {
          return false;
        }
      }
      return failureCount < 1;
    },
  });
}
