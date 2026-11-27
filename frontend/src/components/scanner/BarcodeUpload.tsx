import { AlertCircle, CheckCircle2, ImageUp, Loader2 } from 'lucide-react';
import { type ChangeEvent, type DragEvent, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { useBarcode } from '@/hooks/useBarcode';

export function BarcodeUpload() {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const { status, error, lastResult, decodeFile, reset } = useBarcode();
  const [isDragging, setIsDragging] = useState(false);

  const processFile = async (file: File | undefined) => {
    if (!file) return;
    const decoded = await decodeFile(file);
    if (decoded) {
      navigate(`/audit/${decoded.barcode}`);
    }
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    void processFile(e.target.files?.[0]);
    e.target.value = '';
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    void processFile(e.dataTransfer.files?.[0]);
  };

  return (
    <div className="space-y-3">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`rounded-md border-2 border-dashed p-6 text-center transition-colors ${
          isDragging
            ? 'border-[#1A1A2E] bg-[#F3F4F6]'
            : 'border-[#D1D5DB] bg-[#F8F9FA] hover:border-[#9CA3AF]'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          aria-label="Upload barcode image"
          className="sr-only"
        />

        <div className="mx-auto flex max-w-sm flex-col items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-full border border-[#E5E7EB] bg-white text-[#1A1A2E]">
            {status === 'decoding' ? (
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
            ) : (
              <ImageUp className="h-5 w-5" aria-hidden="true" />
            )}
          </div>

          <div>
            <p className="text-sm font-medium text-[#1A1A2E]">
              {status === 'decoding'
                ? 'Running 3-pass client-side barcode decode…'
                : 'Upload or drop a photo of the product barcode'}
            </p>
            <p className="mt-1 text-xs text-[#525B6B]">
              Uses native BarcodeDetector → ZXing WASM → contrast-enhanced canvas retry. Photo
              never leaves your browser.
            </p>
          </div>

          <button
            type="button"
            disabled={status === 'decoding'}
            onClick={() => {
              reset();
              inputRef.current?.click();
            }}
            className="mt-1 inline-flex items-center rounded-md border border-[#1A1A2E] bg-white px-4 py-2 text-xs font-semibold text-[#1A1A2E] transition-colors hover:bg-[#1A1A2E] hover:text-white disabled:opacity-50"
          >
            Choose Image File
          </button>
        </div>
      </div>

      {status === 'success' && lastResult && (
        <div
          role="status"
          className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800"
        >
          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Decoded <strong className="font-mono">{lastResult.barcode}</strong> via{' '}
            <code className="font-mono">{lastResult.passUsed}</code>.
          </span>
        </div>
      )}

      {status === 'error' && error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
