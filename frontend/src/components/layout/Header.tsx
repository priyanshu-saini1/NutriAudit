import { FlaskConical } from 'lucide-react';
import { Link } from 'react-router-dom';

type HeaderProps = {
  isWarmingBackend?: boolean;
};

export function Header({ isWarmingBackend = false }: HeaderProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-[#E5E7EB] bg-white/95 backdrop-blur-xs">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3 sm:px-6">
        <Link
          to="/"
          className="group flex min-h-[44px] items-center gap-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#282B42]"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#282B42] bg-[#282B42] text-white transition-transform group-hover:scale-[1.02]">
            <FlaskConical className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <span className="font-display text-lg font-bold tracking-tight text-[#282B42]">
              NutriAudit
            </span>
            <p className="text-xs text-[#475063]">Clear Packaged Food &amp; Label Check</p>
          </div>
        </Link>

        {isWarmingBackend && (
          <div
            role="status"
            className="flex items-center gap-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-medium text-amber-900"
          >
            <span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" />
            Waking check engine…
          </div>
        )}
      </div>
    </header>
  );
}
