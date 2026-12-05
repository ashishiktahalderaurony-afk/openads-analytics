import type { PeriodPoint } from '../types';
import { formatCurrency } from '../utils/format';

interface Props {
  points: PeriodPoint[];
  currency: string;
}

export function TimeSeriesChart({ points, currency }: Props) {
  if (points.length === 0) {
    return (
      <p className="text-sm text-slate-400">No time-series points available for this dataset.</p>
    );
  }

  const maxValue = Math.max(
    1,
    ...points.flatMap((p) => [p.metrics.spend, p.metrics.conversion_value])
  );

  return (
    <div className="space-y-3" role="region" aria-label="Spend vs Conversion Value over time">
      <div className="flex items-center gap-4 text-xs text-slate-300">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-sky-400" aria-hidden="true" />
          Spend
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-emerald-400" aria-hidden="true" />
          Conversion Value
        </span>
      </div>

      <div className="space-y-2.5">
        {points.map((pt) => {
          const spendPct = Math.round((pt.metrics.spend / maxValue) * 100);
          const revPct = Math.round((pt.metrics.conversion_value / maxValue) * 100);
          return (
            <div key={pt.period_label} className="space-y-1">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <span className="font-mono">{pt.period_label}</span>
                <span>
                  Spend {formatCurrency(pt.metrics.spend, currency)} · Rev{' '}
                  {formatCurrency(pt.metrics.conversion_value, currency)}
                </span>
              </div>
              <div className="space-y-1">
                <div className="h-2 w-full overflow-hidden rounded bg-slate-800">
                  <div
                    className="h-full rounded bg-sky-400 transition-all"
                    style={{ width: `${spendPct}%` }}
                  />
                </div>
                <div className="h-2 w-full overflow-hidden rounded bg-slate-800">
                  <div
                    className="h-full rounded bg-emerald-400 transition-all"
                    style={{ width: `${revPct}%` }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
