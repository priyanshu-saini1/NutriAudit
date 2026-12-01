import type {
  AuditResult,
  HealthResponse,
  ManualAuditPayload,
  ProductDetail,
} from '@/types/audit';

const RAW_BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? '';
const API_BASE = RAW_BASE.replace(/\/+$/, '');

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const resp = await fetch(url, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...init?.headers,
    },
  });

  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const parsed: unknown = await resp.json();
      if (
        parsed &&
        typeof parsed === 'object' &&
        'detail' in parsed &&
        typeof (parsed as { detail: unknown }).detail === 'string'
      ) {
        detail = (parsed as { detail: string }).detail;
      }
    } catch {
      // keep fallback detail message
    }
    throw new ApiError(resp.status, detail);
  }

  return (await resp.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/v1/health');
}

export function fetchProductByBarcode(barcode: string): Promise<ProductDetail> {
  return requestJson<ProductDetail>(`/api/v1/audit/barcode/${encodeURIComponent(barcode)}`);
}

export function runProductAudit(barcode: string): Promise<AuditResult> {
  return requestJson<AuditResult>('/api/v1/audit', {
    method: 'POST',
    body: JSON.stringify({ barcode }),
  });
}

export function runManualAudit(payload: ManualAuditPayload): Promise<AuditResult> {
  return requestJson<AuditResult>('/api/v1/audit/manual', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
