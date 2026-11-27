import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-md rounded-md border border-[#E5E7EB] bg-[#F8F9FA] p-6 text-center">
      <p className="font-mono text-xs font-bold uppercase tracking-widest text-[#525B6B]">404</p>
      <h1 className="mt-2 text-lg font-bold text-[#1A1A2E]">Page Not Found</h1>
      <p className="mt-1 text-xs text-[#525B6B]">
        Return to product search or barcode scan to audit a packaged food.
      </p>
      <Link
        to="/"
        className="mt-4 inline-flex rounded-md bg-[#1A1A2E] px-4 py-2 text-xs font-medium text-white hover:bg-[#2A2A48]"
      >
        Go Home
      </Link>
    </div>
  );
}
