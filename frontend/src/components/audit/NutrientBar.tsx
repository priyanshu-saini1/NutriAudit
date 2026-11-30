type NutrientBarProps = {
  label: string;
  value: number | null;
  unit: string;
  rdaReference?: number;
  concern?: 'none' | 'medium' | 'high';
};

const BAR_COLORS: Record<'none' | 'medium' | 'high', string> = {
  none: 'bg-[#22C55E]',
  medium: 'bg-[#F59E0B]',
  high: 'bg-[#EF4444]',
};

export function NutrientBar({
  label,
  value,
  unit,
  rdaReference,
  concern = 'none',
}: NutrientBarProps) {
  const safeValue = value !== null && Number.isFinite(value) ? value : null;
  const rdaPct =
    safeValue !== null && rdaReference && rdaReference > 0
      ? Math.min(100, Math.round((safeValue / rdaReference) * 100))
      : null;

  return (
    <div className="space-y-1">
      <div className="flex items-baseline justify-between text-xs">
        <span className="font-medium text-[#282B42]">{label}</span>
        <div className="flex items-baseline gap-2 font-mono tabular-nums">
          <span className="font-semibold text-[#282B42]">
            {safeValue !== null
              ? `${safeValue.toFixed(unit === 'kcal' || unit === 'mg' ? 0 : 1)} ${unit}`
              : '—'}
          </span>
          {rdaPct !== null && (
            <span className="text-[11px] text-[#525B6B]">{rdaPct}% RDA</span>
          )}
        </div>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-[#F3F4F6]">
        {rdaPct !== null && safeValue !== null && (
          <div
            className={`h-full rounded-full transition-all ${BAR_COLORS[concern]}`}
            style={{ width: `${Math.max(rdaPct, safeValue > 0 ? 3 : 0)}%` }}
          />
        )}
      </div>
    </div>
  );
}
