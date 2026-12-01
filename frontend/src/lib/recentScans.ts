import type { VerdictType } from '@/types/audit';

export interface RecentScanEntry {
  barcode: string;
  productName: string;
  verdict: VerdictType;
  scannedAt: number;
}

const STORAGE_KEY = 'nutriaudit_recent_scans_v1';
const MAX_ENTRIES = 6;

export function getRecentScans(): RecentScanEntry[] {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return [];
    }
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (item): item is RecentScanEntry =>
        Boolean(item) &&
        typeof item === 'object' &&
        typeof (item as RecentScanEntry).barcode === 'string' &&
        typeof (item as RecentScanEntry).productName === 'string',
    );
  } catch {
    return [];
  }
}

export function saveRecentScan(entry: Omit<RecentScanEntry, 'scannedAt'>): void {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return;
    }
    const existing = getRecentScans().filter((item) => item.barcode !== entry.barcode);
    const updated: RecentScanEntry[] = [
      { ...entry, scannedAt: Date.now() },
      ...existing,
    ].slice(0, MAX_ENTRIES);
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  } catch {
    // Ignore private-mode storage quota errors
  }
}
