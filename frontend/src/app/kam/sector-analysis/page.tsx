'use client';

import { useEffect, useState } from 'react';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { fetchAPI } from '@/lib/api';

type Sector = {
  sector: string;
  accounts: number;
  active: number;
  terminated: number;
  upsells: number;
};

const metrics = [
  { key: 'active', label: 'Offres actives', color: 'bg-[#4F6CE8]' },
  { key: 'terminated', label: 'Résiliations', color: 'bg-[#CF3E76] dark:bg-[#FA5791]' },
  { key: 'upsells', label: 'Montées en gamme acceptées', color: 'bg-[#087D70] dark:bg-[#33A89A]' },
] as const;

function SectorDistribution({ rows }: { rows: Sector[] }) {
  const ranked = [...rows].sort((a, b) => b.accounts - a.accounts || a.sector.localeCompare(b.sector, 'fr'));
  const maximum = Math.max(1, ...ranked.map(row => row.accounts));

  return (
    <figure className="rounded-[26px] bg-[#F6F5F2] p-5 dark:bg-[#2D2A2D] sm:p-8">
      <figcaption className="mb-5 text-[21px] font-semibold">Nombre d’entreprises par secteur</figcaption>
      <ul className="space-y-4">
        {ranked.map(row => (
          <li key={row.sector} className="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1 sm:grid-cols-[minmax(0,15rem)_1fr_3ch]">
            <span className="break-words text-sm">{row.sector}</span>
            <div className="col-span-2 row-start-2 h-3 rounded-full bg-black/5 dark:bg-white/10 sm:col-span-1 sm:row-start-auto" aria-hidden="true">
              <div className="h-full rounded-full bg-[#4F6CE8]" style={{ width: (row.accounts / maximum) * 100 + '%' }} />
            </div>
            <strong className="col-start-2 row-start-1 text-right text-sm tabular-nums sm:col-start-3 sm:row-start-auto">{row.accounts}</strong>
          </li>
        ))}
      </ul>
    </figure>
  );
}

function SectorChart({ sector, step }: { sector: Sector; step: number }) {
  return (
    <figure className="min-w-0 rounded-[26px] bg-[#F6F5F2] p-5 dark:bg-[#2D2A2D] sm:p-6">
      <figcaption className="mb-4 text-[21px] font-semibold">{sector.sector}</figcaption>
      <div className="relative ml-8">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-44" aria-hidden="true">
          {[4, 3, 2, 1, 0].map(tick => (
            <div key={tick} className="absolute inset-x-0 border-t border-black/10 dark:border-white/10"
              style={{ top: (4 - tick) * 25 + '%' }}>
              <span className="absolute right-full mr-2 -translate-y-1/2 text-xs tabular-nums text-zinc-600 dark:text-zinc-300">{tick * step}</span>
            </div>
          ))}
        </div>
        <ul className="relative grid grid-cols-3 gap-2">
          {metrics.map(metric => (
            <li key={metric.key} className="min-w-0 text-center">
              <div className="relative mx-auto h-44 w-full max-w-12">
                <div className="absolute inset-x-0 bottom-0" style={{ height: (sector[metric.key] / (4 * step)) * 100 + '%' }}>
                  <div className={'h-full rounded-t-md ' + metric.color} aria-hidden="true" />
                  <strong className="absolute inset-x-0 bottom-full tabular-nums text-sm">{sector[metric.key]}</strong>
                </div>
              </div>
              <span className="mt-2 block break-words text-xs leading-5 text-zinc-700 dark:text-zinc-200">{metric.label}</span>
            </li>
          ))}
        </ul>
      </div>
    </figure>
  );
}

export default function SectorAnalyticsPage() {
  const [sector, setSector] = useState('');
  const [rows, setRows] = useState<Sector[]>();
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    fetchAPI('/api/kam/sector-analytics/?days=90', { signal: controller.signal })
      .then(data => setRows(data.chart))
      .catch(() => {
        if (!controller.signal.aborted) setError('Les graphiques sectoriels sont indisponibles.');
      });
    return () => controller.abort();
  }, []);

  const selected = rows?.find(row => row.sector === sector);
  const step = Math.max(1, Math.ceil(Math.max(0, ...(rows ?? []).flatMap(row => metrics.map(metric => row[metric.key]))) / 4));

  return (
    <main className="min-w-0 flex-1 overflow-y-auto px-5 py-6 md:px-9">
      <div className="mx-auto max-w-[1280px] space-y-6 pb-8">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-[34px] font-bold leading-tight">Analyse sectorielle</h1>
          {Boolean(rows?.length) && <label className="flex items-center gap-3 text-sm">
            Secteur
            <select className="max-w-[65vw] rounded-xl bg-white px-4 py-3 dark:bg-[#2D2A2D] focus-visible:outline-2 focus-visible:outline-[#405CCE]"
              value={sector} onChange={event => setSector(event.target.value)}>
              <option value="">Tous les secteurs</option>
              {rows?.map(row => <option key={row.sector}>{row.sector}</option>)}
            </select>
          </label>}
        </header>
        {error ? <p role="alert" className="text-red-700 dark:text-red-300">{error}</p> :
          !rows ? <SkeletonBox height={240} /> :
          rows.length === 0 ? <p>Aucun secteur renseigné dans le portefeuille.</p> :
          !selected ? <SectorDistribution rows={rows} /> :
          <>
            <p className="text-sm text-zinc-600 dark:text-zinc-300">Nombre d’entreprises. Montées en gamme acceptées sur les 90 derniers jours.</p>
            <div className="max-w-2xl">
              <SectorChart sector={selected} step={step} />
            </div>
          </>}
      </div>
    </main>
  );
}

