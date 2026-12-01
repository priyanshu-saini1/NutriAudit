import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="my-auto mx-auto w-full max-w-lg rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-6 sm:p-8">
      <p className="font-mono text-xs font-bold uppercase tracking-widest text-[#475063]">
        Page Not Found
      </p>
      <h1 className="font-display mt-2 text-balance text-2xl font-bold tracking-tight text-[#282B42]">
        We Could Not Find That Page
      </h1>
      <p className="mt-2 text-base leading-relaxed text-[#475063] sm:text-sm">
        That web address does not match a product check page. Go back to scan or type any
        8–14 digit barcode printed on your food packet.
      </p>
      <Link
        to="/"
        className="mt-5 inline-flex min-h-[44px] items-center gap-2 rounded-md bg-[#282B42] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#363A59]"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Barcode Lookup
      </Link>
    </div>
  );
}
