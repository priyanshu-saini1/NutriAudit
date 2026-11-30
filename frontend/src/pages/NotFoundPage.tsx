import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="my-auto mx-auto w-full max-w-lg rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-6 sm:p-8">
      <p className="font-mono text-xs font-bold uppercase tracking-widest text-[#525B6B]">
        404 · Route Not Found
      </p>
      <h1 className="font-display mt-2 text-balance text-2xl font-bold tracking-tight text-[#282B42]">
        No Audit Report at This Address
      </h1>
      <p className="mt-2 text-sm leading-relaxed text-[#525B6B]">
        This URL does not match an audit route. Return to barcode lookup to scan a packaged food
        or enter its 8–14 digit numeric code directly.
      </p>
      <div className="mt-5 rounded border border-[#E5E7EB] bg-white px-4 py-3 text-xs text-[#525B6B]">
        <span className="font-semibold text-[#282B42]">Accepted barcode formats:</span> EAN-13
        (e.g. India <span className="font-mono">890*</span> packs), EAN-8, or 12-digit UPC-A at{' '}
        <span className="font-mono text-[#282B42]">/audit/&lt;digits&gt;</span>.
      </div>
      <Link
        to="/"
        className="mt-5 inline-flex items-center gap-1.5 rounded-md bg-[#282B42] px-4 py-2.5 text-xs font-medium text-white transition-colors hover:bg-[#363A59]"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        Return to Barcode Lookup
      </Link>
    </div>
  );
}
