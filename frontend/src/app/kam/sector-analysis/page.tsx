'use client';

import { useState } from 'react';
import { AdoptionTrend, MonthlyMovements, HorizontalComparison } from '@/components/kam/SectorAnalyticsCharts';
import { sectorAnalyticsPreview, monthlyAnalytics, periodAnalytics, offerPeriod, type AnalyticsMetric } from '@/lib/sectorAnalyticsPreview';

const periodOptions = [{ value: 6, label: '6 derniers mois' }, { value: 3, label: '3 derniers mois' }];
const comparisonMetrics = [
  { key: 'active', label: 'Entreprises équipées' }, { key: 'adopted', label: 'Nouvelles adoptions' },
  { key: 'terminated', label: 'Résiliations' }, { key: 'upsells', label: 'Montées en gamme' },
] as const;
const offerMetrics = [
  { key: 'active', label: 'Offres actives en décembre' },
  { key: 'terminated', label: 'Résiliations sur la période' },
  { key: 'upsells', label: 'Montées en gamme sur la période' },
] as const;
const selectStyle = 'min-h-11 max-w-full rounded-xl bg-white px-4 py-3 text-[14px] dark:bg-[#2D2A2D] focus-visible:outline-2 focus-visible:outline-[#405CCE]';

export default function SectorAnalyticsPage() {
  const [sectorId, setSectorId] = useState('');
  const [duration, setDuration] = useState(6);
  const [comparisonMetric, setComparisonMetric] = useState<AnalyticsMetric>('active');
  const selected = sectorAnalyticsPreview.find(sector => sector.id === sectorId);
  const sectors = selected ? [selected] : sectorAnalyticsPreview;
  const rows = monthlyAnalytics(sectors, duration);
  const totals = periodAnalytics(sectors, duration);
  const accounts = sectors.reduce((sum, sector) => sum + sector.accounts, 0);
  const change = rows.at(-1)!.active - rows[0].active;
  const overview = sectorAnalyticsPreview.map(sector => ({ label: sector.name, ...periodAnalytics([sector], duration) }))
    .sort((a, b) => b[comparisonMetric] - a[comparisonMetric]);
  const offers = selected?.offers.map(offer => ({ label: offer.name, ...offerPeriod([offer], duration) }))
    .sort((a, b) => b.active - a.active);
  const rangeLabel = `${rows[0].full} – ${rows.at(-1)!.full}`;

  return <main className="min-w-0 flex-1 overflow-y-auto px-5 py-6 md:px-9 [--analytics-blue:#405CCE] [--analytics-pink:#D13C76] [--analytics-teal:#087D70] dark:[--analytics-blue:#7E96FF] dark:[--analytics-pink:#FA5791] dark:[--analytics-teal:#33A89A]">
    <div className="mx-auto max-w-[1280px] space-y-6 pb-8">
      <header className="flex flex-wrap items-start justify-between gap-5">
        <div>
          <p className="mb-2 text-[13px] font-semibold text-[#405CCE] dark:text-[#AAB9FF]">{selected?.name ?? 'Tous les secteurs'}</p>
          <h1 className="text-[34px] font-bold leading-tight">Analyse sectorielle</h1>
          <p className="mt-2 text-[14px] text-zinc-600 dark:text-zinc-300">Adoption des offres, résiliations et montées en gamme.</p>
        </div>
        <div className="flex w-full flex-wrap gap-3 sm:w-auto">
          <label className="grid min-w-0 flex-1 gap-2 text-[11px] text-zinc-500 dark:text-zinc-300 sm:flex-none">
            Secteur d’activité
            <select className={selectStyle} value={sectorId} onChange={event => setSectorId(event.target.value)}>
              <option value="">Tous les secteurs</option>
              {sectorAnalyticsPreview.map(sector => <option value={sector.id} key={sector.id}>{sector.name}</option>)}
            </select>
          </label>
          <label className="grid gap-2 text-[11px] text-zinc-500 dark:text-zinc-300">
            Période
            <select className={selectStyle} value={duration} onChange={event => setDuration(Number(event.target.value))}>
              {periodOptions.map(period => <option key={period.value} value={period.value}>{period.label}</option>)}
            </select>
          </label>
        </div>
      </header>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-live="polite">
        <article className="rounded-[26px] bg-[#E9EDFF] p-5 text-[#3048B7] dark:bg-[#333D63] dark:text-[#DBE2FF]">
          <p className="text-[13px] font-medium">Entreprises équipées</p>
          <p className="mt-2 text-[34px] font-semibold leading-tight tabular-nums">{totals.active}<span className="ml-2 text-[14px] font-normal opacity-75">sur {accounts}</span></p>
          <p className="mt-2 text-[11px]">{change >= 0 ? '+' : ''}{change} depuis {rows[0].label.toLowerCase()} · au moins une offre active</p>
        </article>
        {comparisonMetrics.slice(1).map(metric => <article key={metric.key} className="rounded-[26px] bg-white p-5 dark:bg-[#2D2A2D]">
          <p className="text-[13px] text-zinc-600 dark:text-zinc-300">{metric.label}</p>
          <p className="mt-2 text-[34px] font-semibold leading-tight tabular-nums">{totals[metric.key]}</p>
          <p className="mt-2 text-[11px] text-zinc-500 dark:text-zinc-300">entreprises sur la période sélectionnée</p>
        </article>)}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[13px] text-zinc-500 dark:text-zinc-300">
        <p>{rangeLabel}</p><p>{selected ? '4 offres suivies' : '6 secteurs d’activité'}</p>
      </div>
      <div className="grid min-w-0 gap-6 xl:grid-cols-[1.2fr_1fr]">
        <AdoptionTrend rows={rows} />
        <MonthlyMovements rows={rows} />
      </div>

      {selected && offers ? <HorizontalComparison title={`Offres adoptées · ${selected.name}`} rows={offers} metrics={offerMetrics} /> :
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-[21px] font-semibold">Comparaison des secteurs</h2>
            <label className="flex items-center gap-3 text-[13px] text-zinc-600 dark:text-zinc-300">Indicateur
              <select className={selectStyle} value={comparisonMetric} onChange={event => setComparisonMetric(event.target.value as AnalyticsMetric)}>
                {comparisonMetrics.map(metric => <option key={metric.key} value={metric.key}>{metric.label}</option>)}
              </select>
            </label>
          </div>
          <HorizontalComparison title={comparisonMetrics.find(metric => metric.key === comparisonMetric)!.label}
            rows={overview} metrics={comparisonMetrics.filter(metric => metric.key === comparisonMetric)} />
        </section>}
      <p className="text-[11px] leading-relaxed text-zinc-500 dark:text-zinc-300">
        Comptage d’entreprises distinctes par indicateur. Une entreprise peut détenir plusieurs offres et apparaître dans plusieurs mouvements.
      </p>
    </div>
  </main>;
}
