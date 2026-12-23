'use client';

import { useId, useState } from 'react';
import { type MonthlyCounts, type AnalyticsMetric, type AnalyticsCounts } from '@/lib/sectorAnalyticsPreview';

export const analyticsPalette = {
  active: 'var(--analytics-blue, #405CCE)', adopted: 'var(--analytics-blue, #405CCE)',
  terminated: 'var(--analytics-pink, #D13C76)', upsells: 'var(--analytics-teal, #087D70)',
};
export const flowMetrics = [
  { key: 'adopted', label: 'Adoptions' }, { key: 'terminated', label: 'Résiliations' },
  { key: 'upsells', label: 'Montées en gamme' },
] as const;
const niceMaximum = (value: number) => Math.max(4, Math.ceil(value / 4 / 5) * 5 * 4);
const panel = 'min-w-0 rounded-[26px] bg-white p-5 dark:bg-[#2D2A2D] sm:p-6';

export function AnalyticsLegend({ metrics = flowMetrics }: {
  metrics?: ReadonlyArray<{ key: AnalyticsMetric; label: string }>;
}) {
  return <ul className="flex flex-wrap gap-x-5 gap-y-2 text-[13px] text-zinc-600 dark:text-zinc-300">
    {metrics.map(metric => <li key={metric.key} className="flex items-center gap-2">
      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: analyticsPalette[metric.key] }} aria-hidden="true" />
      {metric.label}
    </li>)}
  </ul>;
}

export function AdoptionTrend({ rows }: { rows: MonthlyCounts[] }) {
  const [focusedMonth, setFocusedMonth] = useState<number | null>(null);
  const gradient = useId().replaceAll(':', '');
  const selected = rows.find(row => row.monthIndex === focusedMonth) ?? rows.at(-1)!;
  const maximum = niceMaximum(Math.max(...rows.map(row => row.active)));
  const x = (index: number) => 40 + index * (480 / Math.max(1, rows.length - 1));
  const y = (value: number) => 205 - value / maximum * 170;
  const path = rows.map((row, index) => `${index ? 'L' : 'M'}${x(index)},${y(row.active)}`).join(' ');
  return <figure className={panel}>
    <figcaption className="text-[21px] font-semibold">Évolution des entreprises équipées</figcaption>
    <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
      <strong className="text-[34px] leading-tight tabular-nums text-[#405CCE] dark:text-[#AAB9FF]">{selected.active}</strong>
      <span className="text-[13px] text-zinc-500 dark:text-zinc-300">entreprises · {selected.full}</span>
    </div>
    <div className="overflow-x-auto">
      <svg viewBox="0 0 560 250" className="mt-2 w-full min-w-[350px]" role="img" aria-label="Évolution mensuelle des entreprises ayant au moins une offre active">
        <defs><linearGradient id={gradient} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={analyticsPalette.active} stopOpacity="0.18" /><stop offset="100%" stopColor={analyticsPalette.active} stopOpacity="0" />
        </linearGradient></defs>
        {[0, 1, 2, 3, 4].map(tick => <g key={tick}>
          <line x1="40" x2="520" y1={y(tick * maximum / 4)} y2={y(tick * maximum / 4)} stroke="currentColor" className="text-black/5 dark:text-white/10" />
          <text x="29" y={y(tick * maximum / 4) + 4} textAnchor="end" fontSize="13" fill="currentColor" className="text-zinc-500 dark:text-zinc-300">{tick * maximum / 4}</text>
        </g>)}
        <path d={`${path} L${x(rows.length - 1)},205 L40,205 Z`} fill={`url(#${gradient})`} />
        <path d={path} stroke={analyticsPalette.active} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" fill="none" />
        {rows.map((row, index) => <g key={row.full}>
          <text x={x(index)} y="234" textAnchor="middle" fontSize="13" fill="currentColor" className="text-zinc-500 dark:text-zinc-300">{row.label}</text>
          <circle cx={x(index)} cy={y(row.active)} r={row.monthIndex === selected.monthIndex ? 6 : 4} fill={analyticsPalette.active} stroke="white" strokeWidth="2" />
          <circle cx={x(index)} cy={y(row.active)} r="16" fill="transparent" tabIndex={0}
            className="cursor-crosshair focus-visible:outline-2 focus-visible:outline-[#405CCE]" aria-label={`${row.full} : ${row.active} entreprises équipées`}
            onMouseEnter={() => setFocusedMonth(row.monthIndex)} onFocus={() => setFocusedMonth(row.monthIndex)}>
            <title>{row.full} : {row.active} entreprises équipées</title>
          </circle>
        </g>)}
      </svg>
    </div>
    <ul className="sr-only">{rows.map(row => <li key={row.full}>{row.full} : {row.active} entreprises équipées.</li>)}</ul>
    <p className="text-[13px] text-zinc-500 dark:text-zinc-300">Entreprises ayant au moins une offre active à la fin de chaque mois.</p>
  </figure>;
}

export function MonthlyMovements({ rows }: { rows: MonthlyCounts[] }) {
  const maximum = niceMaximum(Math.max(...rows.flatMap(row => flowMetrics.map(metric => row[metric.key]))));
  return <figure className={panel}>
    <figcaption className="mb-3 text-[21px] font-semibold">Mouvements par mois</figcaption>
    <AnalyticsLegend />
    <div className="relative mt-7 pl-7">
      {[0, 1, 2, 3, 4].map(tick => <div key={tick} className="pointer-events-none absolute inset-x-7 h-px bg-black/5 dark:bg-white/10"
        style={{ top: (4 - tick) * 48 }}>
        <span className="absolute right-full mr-2 -translate-y-1/2 text-[11px] tabular-nums text-zinc-500 dark:text-zinc-300">{tick * maximum / 4}</span>
      </div>)}
      <ul className="relative grid gap-3" style={{ gridTemplateColumns: `repeat(${rows.length}, minmax(0, 1fr))` }}>
        {rows.map(row => <li key={row.full}>
          <div className="flex h-48 items-end justify-center gap-1">
            {flowMetrics.map(metric => <div key={metric.key} className="relative w-3 max-w-[25%] rounded-t-sm"
              style={{ height: `${row[metric.key] / maximum * 100}%`, backgroundColor: analyticsPalette[metric.key] }}
              title={`${row.full} · ${metric.label} : ${row[metric.key]}`}>
              <span className="absolute bottom-full left-1/2 mb-1 -translate-x-1/2 text-[10px] tabular-nums text-zinc-600 dark:text-zinc-300" aria-hidden="true">{row[metric.key]}</span>
              <span className="sr-only">{row.full} : {row[metric.key]} {metric.label}.</span>
            </div>)}
          </div>
          <span className="mt-3 block text-center text-[11px] text-zinc-500 dark:text-zinc-300">{row.label}</span>
        </li>)}
      </ul>
    </div>
    <p className="mt-5 text-[13px] text-zinc-500 dark:text-zinc-300">Entreprises distinctes par mouvement et par mois.</p>
  </figure>;
}

export function HorizontalComparison({ title, rows, metrics }: {
  title: string; rows: Array<AnalyticsCounts & { label: string }>;
  metrics: ReadonlyArray<{ key: AnalyticsMetric; label: string }>;
}) {
  const maximum = Math.max(1, ...rows.flatMap(row => metrics.map(metric => row[metric.key])));
  return <figure className={panel}>
    <figcaption className="mb-3 text-[21px] font-semibold">{title}</figcaption>
    <AnalyticsLegend metrics={metrics} />
    <ul className="mt-6 space-y-5">
      {rows.map(row => <li key={row.label} className="grid items-center gap-3 lg:grid-cols-[minmax(0,15rem)_1fr]">
        <span className="text-[14px] font-medium">{row.label}</span>
        <ul className="space-y-2">
          {metrics.map(metric => <li key={metric.key} className="flex items-center gap-3">
            <div className="h-2.5 min-w-0 flex-1 rounded-full bg-black/5 dark:bg-white/10" aria-hidden="true">
              <div className="h-full rounded-full" style={{ width: `${row[metric.key] / maximum * 100}%`, backgroundColor: analyticsPalette[metric.key] }} />
            </div>
            <span className="w-8 text-right text-[13px] font-semibold tabular-nums"><span className="sr-only">{metric.label} : </span>{row[metric.key]}</span>
          </li>)}
        </ul>
      </li>)}
    </ul>
  </figure>;
}
