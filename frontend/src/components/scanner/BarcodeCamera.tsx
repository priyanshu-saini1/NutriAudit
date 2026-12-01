import { AlertCircle, Camera, Loader2, RefreshCw, Smartphone } from 'lucide-react';
import { type ChangeEvent, useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { useBarcode } from '@/hooks/useBarcode';

export function BarcodeCamera() {
  const navigate = useNavigate();
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const nativeInputRef = useRef<HTMLInputElement>(null);

  const [cameraState, setCameraState] = useState<'idle' | 'starting' | 'active' | 'denied'>('idle');
  const [cameraMessage, setCameraMessage] = useState<string | null>(null);

  const { status, error, decodeVideoFrame, decodeFile, reset } = useBarcode();

  const stopStream = useCallback(() => {
    if (streamRef.current) {
      for (const track of streamRef.current.getTracks()) {
        track.stop();
      }
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const startCamera = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraState('denied');
      setCameraMessage(
        'Live camera API unavailable in this browser context. Use the rear-camera capture button below.',
      );
      return;
    }

    reset();
    setCameraState('starting');
    setCameraMessage(null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: 'environment' },
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      });

      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraState('active');
    } catch {
      stopStream();
      setCameraState('denied');
      setCameraMessage(
        'Camera permission denied or device unavailable. Use Native Rear Camera (Autofocus) below or enter the barcode manually.',
      );
    }
  }, [reset, stopStream]);

  useEffect(() => {
    return () => {
      stopStream();
    };
  }, [stopStream]);

  const handleCaptureAndAudit = async () => {
    if (!videoRef.current) return;
    const decoded = await decodeVideoFrame(videoRef.current);
    if (decoded) {
      stopStream();
      navigate(`/audit/${decoded.barcode}`);
    }
  };

  const handleNativeCapture = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    const decoded = await decodeFile(file);
    if (decoded) {
      stopStream();
      navigate(`/audit/${decoded.barcode}`);
    }
  };

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-md border border-[#E5E7EB] bg-[#282B42]">
        <video
          ref={videoRef}
          playsInline
          muted
          className={`w-full object-cover ${cameraState === 'active' ? 'h-72 sm:h-80' : 'h-48 opacity-20'
            }`}
        />

        {/* Barcode alignment reticle overlay when active */}
        {cameraState === 'active' && (
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
            <div className="relative h-28 w-4/5 max-w-xs rounded border border-red-400/80 bg-black/10 shadow-[0_0_0_9999px_rgba(15,23,42,0.42)]">
              <span className="absolute -left-0.5 -top-0.5 h-4 w-4 border-l-2 border-t-2 border-red-500" />
              <span className="absolute -right-0.5 -top-0.5 h-4 w-4 border-r-2 border-t-2 border-red-500" />
              <span className="absolute -bottom-0.5 -left-0.5 h-4 w-4 border-b-2 border-l-2 border-red-500" />
              <span className="absolute -bottom-0.5 -right-0.5 h-4 w-4 border-b-2 border-r-2 border-red-500" />
              <span className="absolute bottom-1.5 left-1/2 -translate-x-1/2 whitespace-nowrap rounded bg-black/70 px-2 py-0.5 font-mono text-[10px] text-white">
                Align barcode inside frame
              </span>
            </div>
          </div>
        )}

        {/* Initial / permission state prompt inside viewfinder */}
        {cameraState !== 'active' && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-4 text-center text-white">
            <Camera className="h-7 w-7 text-white/85" aria-hidden="true" />
            <p className="max-w-xs text-sm text-white/90">
              Camera stays off until you tap below. Scans run privately on your phone.
            </p>
            <button
              type="button"
              disabled={cameraState === 'starting'}
              onClick={() => {
                void startCamera();
              }}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-md bg-white px-4 py-2 text-sm font-semibold text-[#282B42] hover:bg-[#F3F4F6] disabled:opacity-60"
            >
              {cameraState === 'starting' ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Starting Camera…
                </>
              ) : (
                <>
                  <Camera className="h-4 w-4" aria-hidden="true" />
                  Start Camera Viewfinder
                </>
              )}
            </button>
          </div>
        )}
      </div>

      {/* Action bar: Shutter + Mobile Native Rear Autofocus Fallback */}
      <div className="flex flex-col gap-2 sm:flex-row">
        {cameraState === 'active' && (
          <button
            type="button"
            disabled={status === 'decoding'}
            onClick={() => {
              void handleCaptureAndAudit();
            }}
            className="inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-md bg-[#282B42] px-4 py-2 text-sm font-semibold text-white hover:bg-[#363A59] disabled:opacity-60"
          >
            {status === 'decoding' ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                Reading Barcode…
              </>
            ) : (
              <>
                <Camera className="h-4 w-4" aria-hidden="true" />
                Capture &amp; Check
              </>
            )}
          </button>
        )}

        <input
          ref={nativeInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          onChange={handleNativeCapture}
          aria-label="Take a photo of the barcode using phone camera"
          className="sr-only"
        />
        <button
          type="button"
          disabled={status === 'decoding'}
          onClick={() => nativeInputRef.current?.click()}
          className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md border border-[#D1D5DB] bg-white px-4 py-2 text-sm font-semibold text-[#282B42] hover:border-[#282B42] hover:bg-[#F8F9FA]"
        >
          <Smartphone className="h-4 w-4" aria-hidden="true" />
          Use Phone Camera Photo
        </button>

        {cameraState === 'active' && (
          <button
            type="button"
            onClick={() => {
              stopStream();
              setCameraState('idle');
            }}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-md border border-[#E5E7EB] px-4 py-2 text-sm font-medium text-[#475063] hover:bg-[#F8F9FA]"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Stop
          </button>
        )}
      </div>

      {(cameraMessage || error) && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-3.5 py-3 text-sm text-red-900"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            {error ?? cameraMessage} If camera focus stays blurry on shiny wrappers, switch to{' '}
            <strong>Enter Code</strong> and type the digits below the bars.
          </span>
        </div>
      )}
    </div>
  );
}
