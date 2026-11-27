import { afterEach, describe, expect, it, vi } from 'vitest';

import { BarcodeDecodeError, decodeBarcodeFromFile } from '@/lib/barcodeDecoder';

// Mock html5-qrcode so WASM doesn't need canvas binary decoding in jsdom
vi.mock('html5-qrcode', () => ({
  Html5QrcodeSupportedFormats: {
    EAN_13: 0,
    EAN_8: 1,
    UPC_A: 2,
    UPC_E: 3,
    CODE_128: 4,
  },
  Html5Qrcode: class {
    scanFile = vi.fn().mockRejectedValue(new Error('not found in test'));
    clear = vi.fn();
  },
}));

describe('decodeBarcodeFromFile 3-pass fallback pipeline', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    delete (window as unknown as { BarcodeDetector?: unknown }).BarcodeDetector;
  });

  function stubSuccessfulImageLoad(width = 100, height = 40) {
    vi.stubGlobal('URL', {
      ...URL,
      createObjectURL: vi.fn(() => 'blob:mock-barcode'),
      revokeObjectURL: vi.fn(),
    });

    class MockImage {
      naturalWidth = width;
      naturalHeight = height;
      width = width;
      height = height;
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      set src(_val: string) {
        queueMicrotask(() => this.onload?.());
      }
    }
    vi.stubGlobal('Image', MockImage);
  }

  it('uses Pass 1 native BarcodeDetector when available and valid EAN-13 returned', async () => {
    stubSuccessfulImageLoad();
    (window as unknown as { BarcodeDetector: unknown }).BarcodeDetector = class {
      detect = vi.fn().mockResolvedValue([{ rawValue: '8901058000290' }]);
    };

    const file = new File(['dummy'], 'barcode.png', { type: 'image/png' });
    const res = await decodeBarcodeFromFile(file);

    expect(res.barcode).toBe('8901058000290');
    expect(res.passUsed).toBe('native-detector');
  });

  it('throws BarcodeDecodeError with actionable guidance when all 3 passes fail', async () => {
    stubSuccessfulImageLoad(0, 0);
    const file = new File(['dummy'], 'blurry.png', { type: 'image/png' });

    await expect(decodeBarcodeFromFile(file)).rejects.toBeInstanceOf(BarcodeDecodeError);
  });
});
