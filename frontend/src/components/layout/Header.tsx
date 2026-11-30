import { FlaskConical } from 'lucide-react';
import { Link } from 'react-router-dom';

type HeaderProps = {
  isWarmingBackend?: boolean;
};

export function Header({ isWarmingBackend = false }: HeaderProps) {
  return (
    <header className="border-b border-[#E5E7EB] bg-white/95 backdrop-blur-xs sticky top-0 z-30">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3.5 sm:px-6">
        <Link to="/" className="group flex items-center gap-3 focus:outline-none">
          <div className="flex h-9 w-9 items-center justify-center rounded-md border border-[#282B42] bg-[#282B42] text-white transition-transform group-hover:scale-[1.02]">
            <FlaskConical className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <span className="font-display text-base font-bold tracking-tight text-[#282B42]">
              NutriAudit
            </span>
            <p className="text-xs text-[#525B6B]">
              Packaged Food Ingredient &amp; Additive Audit
            </p>
          </div>
        </Link>

        {isWarmingBackend && (
          <div
            role="status"
            className="flex items-center gap-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800"
          >
            <span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" />
            Connecting to audit engine…
          </div>
        )}
      </div>
    </header>
  );
}
