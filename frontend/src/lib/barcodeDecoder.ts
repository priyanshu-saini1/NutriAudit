/**
 * Pure client-side multi-pass barcode decoder.
 * Barcode photos never leave the user's device.
 *
 * Pass 1: Native BarcodeDetector API (Chrome / Edge / Android WebView)
 * Pass 2: html5-qrcode ZXing WASM file scanner (Safari / Firefox fallback)
 * Pass 3: Contrast + grayscale + sharpen canvas enhancement -> retry Pass 1 & Pass 2
 */
import { BARCODE_PATTERN } from '@/lib/constants';

export interface DecodeResult {
  barcode: string;
  passUsed: 'native-detector' | 'zxing-wasm' | 'contrast-enhanced-retry';
}

export class BarcodeDecodeError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'BarcodeDecodeError';
  }
}

interface NativeBarcodeMatch {
  rawValue: string;
}

interface NativeBarcodeDetector {
  detect(source: ImageBitmapSource): Promise<NativeBarcodeMatch[]>;
}

interface NativeBarcodeDetectorCtor {
  new (options?: { formats?: string[] }): NativeBarcodeDetector;
}

const SUPPORTED_FORMATS = ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'code_128'];

function normalizeDecodedDigits(raw: string): string | null {
  const digits = raw.replace(/\D/g, '');
  return BARCODE_PATTERN.test(digits) ? digits : null;
}

async function detectWithNativeApi(source: ImageBitmapSource): Promise<string | null> {
  const win = window as unknown as { BarcodeDetector?: NativeBarcodeDetectorCtor };
  if (typeof win.BarcodeDetector !== 'function') {
    return null;
  }
  try {
    const detector = new win.BarcodeDetector({ formats: SUPPORTED_FORMATS });
    const matches = await detector.detect(source);
    for (const m of matches) {
      const normalized = normalizeDecodedDigits(m.rawValue);
      if (normalized) {
        return normalized;
      }
    }
  } catch {
    return null;
  }
  return null;
}

async function detectWithZxingFile(file: File): Promise<string | null> {
  const { Html5Qrcode, Html5QrcodeSupportedFormats } = await import('html5-qrcode');
  const containerId = `nutriaudit-zxing-scratch-${Math.random().toString(36).slice(2, 8)}`;
  const holder = document.createElement('div');
  holder.id = containerId;
  holder.style.display = 'none';
  document.body.appendChild(holder);

  const scanner = new Html5Qrcode(containerId, {
    formatsToSupport: [
      Html5QrcodeSupportedFormats.EAN_13,
      Html5QrcodeSupportedFormats.EAN_8,
      Html5QrcodeSupportedFormats.UPC_A,
      Html5QrcodeSupportedFormats.UPC_E,
      Html5QrcodeSupportedFormats.CODE_128,
    ],
    useBarCodeDetectorIfSupported: false,
    verbose: false,
  });

  try {
    const raw = await scanner.scanFile(file, false);
    return normalizeDecodedDigits(raw);
  } catch {
    return null;
  } finally {
    try {
      scanner.clear();
    } catch {
      // ignore cleanup error if nothing rendered
    }
    holder.remove();
  }
}

/**
 * Render source image into an offscreen canvas with grayscale + 1.8x linear contrast stretch
 * for Pass 3 retry when lighting/blur prevents Pass 1 & Pass 2 from reading thin bars.
 */
function buildContrastEnhancedCanvas(
  source: CanvasImageSource,
  width: number,
  height: number,
): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) {
    throw new BarcodeDecodeError('Canvas 2D context unavailable for contrast enhancement.');
  }

  ctx.drawImage(source, 0, 0, width, height);
  const img = ctx.getImageData(0, 0, width, height);
  const data = img.data;
  const contrastFactor = 1.85;

  for (let i = 0; i < data.length; i += 4) {
    const lum = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
    const adjusted = Math.min(255, Math.max(0, (lum - 128) * contrastFactor + 128));
    data[i] = adjusted;
    data[i + 1] = adjusted;
    data[i + 2] = adjusted;
  }
  ctx.putImageData(img, 0, 0);
  return canvas;
}

function canvasToPngFile(canvas: HTMLCanvasElement, name: string): Promise<File> {
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (!blob) {
        reject(new BarcodeDecodeError('Failed to encode enhanced image frame.'));
        return;
      }
      resolve(new File([blob], name, { type: 'image/png' }));
    }, 'image/png');
  });
}

function loadImageElement(file: File): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      resolve(img);
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new BarcodeDecodeError('Unable to read image file.'));
    };
    img.src = url;
  });
}

export async function decodeBarcodeFromFile(file: File): Promise<DecodeResult> {
  const img = await loadImageElement(file);

  // Pass 1: native BarcodeDetector on loaded image
  const pass1 = await detectWithNativeApi(img);
  if (pass1) {
    return { barcode: pass1, passUsed: 'native-detector' };
  }

  // Pass 2: html5-qrcode ZXing WASM
  const pass2 = await detectWithZxingFile(file);
  if (pass2) {
    return { barcode: pass2, passUsed: 'zxing-wasm' };
  }

  // Pass 3: contrast-enhanced grayscale retry pass
  const width = img.naturalWidth || img.width;
  const height = img.naturalHeight || img.height;
  if (width > 0 && height > 0) {
    const enhanced = buildContrastEnhancedCanvas(img, width, height);
    const pass3Native = await detectWithNativeApi(enhanced);
    if (pass3Native) {
      return { barcode: pass3Native, passUsed: 'contrast-enhanced-retry' };
    }
    const enhancedFile = await canvasToPngFile(enhanced, 'enhanced-barcode.png');
    const pass3Zxing = await detectWithZxingFile(enhancedFile);
    if (pass3Zxing) {
      return { barcode: pass3Zxing, passUsed: 'contrast-enhanced-retry' };
    }
  }

  throw new BarcodeDecodeError(
    'Could not read a valid EAN/UPC barcode from this image. Try closer focus and flat lighting.',
  );
}

export async function decodeBarcodeFromVideoFrame(video: HTMLVideoElement): Promise<DecodeResult> {
  const width = video.videoWidth;
  const height = video.videoHeight;
  if (!width || !height) {
    throw new BarcodeDecodeError('Camera stream has no active video frame yet.');
  }

  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) {
    throw new BarcodeDecodeError('Canvas 2D context unavailable.');
  }
  ctx.drawImage(video, 0, 0, width, height);

  // Pass 1 directly on frame canvas
  const pass1 = await detectWithNativeApi(canvas);
  if (pass1) {
    return { barcode: pass1, passUsed: 'native-detector' };
  }

  // Pass 2 + Pass 3 via File pipeline
  const frameFile = await canvasToPngFile(canvas, 'camera-capture.png');
  return decodeBarcodeFromFile(frameFile);
}
