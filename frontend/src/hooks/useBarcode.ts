import { useCallback, useState } from 'react';

import {
  BarcodeDecodeError,
  type DecodeResult,
  decodeBarcodeFromFile,
  decodeBarcodeFromVideoFrame,
} from '@/lib/barcodeDecoder';

export type DecodeStatus = 'idle' | 'decoding' | 'success' | 'error';

export function useBarcode() {
  const [status, setStatus] = useState<DecodeStatus>('idle');
  const [error, setError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<DecodeResult | null>(null);

  const reset = useCallback(() => {
    setStatus('idle');
    setError(null);
    setLastResult(null);
  }, []);

  const decodeFile = useCallback(async (file: File): Promise<DecodeResult | null> => {
    setStatus('decoding');
    setError(null);
    try {
      const result = await decodeBarcodeFromFile(file);
      setLastResult(result);
      setStatus('success');
      return result;
    } catch (err: unknown) {
      const msg =
        err instanceof BarcodeDecodeError || err instanceof Error
          ? err.message
          : 'Unable to decode barcode image.';
      setError(msg);
      setStatus('error');
      return null;
    }
  }, []);

  const decodeVideoFrame = useCallback(
    async (video: HTMLVideoElement): Promise<DecodeResult | null> => {
      setStatus('decoding');
      setError(null);
      try {
        const result = await decodeBarcodeFromVideoFrame(video);
        setLastResult(result);
        setStatus('success');
        return result;
      } catch (err: unknown) {
        const msg =
          err instanceof BarcodeDecodeError || err instanceof Error
            ? err.message
            : 'Unable to decode barcode from camera frame.';
        setError(msg);
        setStatus('error');
        return null;
      }
    },
    [],
  );

  return {
    status,
    error,
    lastResult,
    decodeFile,
    decodeVideoFrame,
    reset,
  };
}
