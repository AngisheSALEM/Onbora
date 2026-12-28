'use client';

import { useEffect, useState } from 'react';
import { fetchAPI } from '@/lib/api';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';

type Offer = { id: number; name: string; views: number; proposed: number; declined: number; active: number; terminated: number; upsells: number };
type SectorData = { data_status: 'available' | 'insufficient_data'; as_of: string; sectors: string[]; company_count: number; offers: Offer[] };

export default function SectorAnalyticsPage() {
  const [sector, setSector] = useState('');
  const [days, setDays] = useState(90);
  const [data, setData] = useState<SectorData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams({ days: String(days) });
    if (sector) query.set('sector', sector);
    fetchAPI(`/api/kam/sector-analytics/?${query}`, { signal: controller.signal })
      .then((result: SectorData) => { if (!controller.signal.aborted) setData(result); })
      .catch(() => { if (!controller.signal.aborted) setError('Les indicateurs ne sont pas disponibles. Réessayez dans un instant.'); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [sector, days, revision]);

  const reload = () => { setLoading(true); setError(''); setRevision(value => value + 1); };
  const offers = data?.offers.filter(offer => offer.active || offer.proposed || offer.views || offer.terminated || offer.upsells) ?? [];
  const selectStyle = 'min-h-11 rounded-full bg-white px-4 py-2 text-[14px] dark:bg-[#2F2C30] focus-visible:outline-2 focus-visible:outline-[#4F6CE8]';

  return <main className="min-w-0 flex-1 overflow-y-auto px-5 py-6 md:px-9">
    <div className="mx-auto max-w-[1280px] space-y-6 pb-8">
      <header className="flex flex-wrap items-start justify-between gap-5">
        <div>
          <h1 className="text-[34px] font-bold leading-tight">Analyse sectorielle</h1>
          <p className="mt-2 text-[14px] leading-[22px] text-zinc-600 dark:text-zinc-300">Offres actives et suivi commercial de votre portefeuille.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <label className="grid gap-2 text-[13px] text-zinc-500">Secteur
            <select className={selectStyle} value={sector} onChange={event => { setLoading(true); setError(''); setSector(event.target.value); }}>
              <option value="">Tous les secteurs</option>
              {data?.sectors.map(value => <option key={value} value={value}>{value}</option>)}
            </select>
          </label>
          <label className="grid gap-2 text-[13px] text-zinc-500">Période de suivi
            <select className={selectStyle} value={days} onChange={event => { setLoading(true); setError(''); setDays(Number(event.target.value)); }}>
              {[30, 90, 180].map(value => <option key={value} value={value}>{value} derniers jours</option>)}
            </select>
          </label>
        </div>
      </header>
      <section aria-live="polite" aria-busy={loading}>
        {loading ? <div className="space-y-4"><SkeletonBox height={80} /><SkeletonBox height={200} /></div> :
          error ? <div className="space-y-4 rounded-[26px] bg-white p-6 dark:bg-[#2F2C30]" role="alert">
            <p className="text-[14px]">{error}</p>
            <button className="min-h-11 rounded-full bg-[#4F6CE8] px-5 text-[14px] text-white" onClick={reload}>Réessayer</button>
          </div> : data?.data_status !== 'available' ? <div className="space-y-3 rounded-[26px] bg-white p-8 dark:bg-[#2F2C30]">
            <Icons.FileText size={26} className="text-zinc-500" />
            <h2 className="text-[21px] font-semibold">Données insuffisantes</h2>
            <p className="text-[14px] leading-[22px] text-zinc-500">Les indicateurs seront disponibles lorsque des contrats ou des actions commerciales seront renseignés sur cette période.</p>
          </div> : <div className="space-y-6">
            <p className="text-[13px] text-zinc-500">{data.company_count} entreprises dans le périmètre · Mise à jour {new Date(data.as_of).toLocaleDateString('fr-FR')}</p>
            <div className="overflow-x-auto rounded-[26px] bg-white p-5 dark:bg-[#2F2C30]">
              <table className="w-full text-left text-[14px]">
                <caption className="pb-4 text-left text-[21px] font-semibold">Offres et actions enregistrées</caption>
                <thead><tr className="border-b border-black/10 dark:border-white/10">
                  {['Offre', 'Contrats actifs', 'Propositions', 'Refus', 'Montées en gamme'].map(label => <th key={label} scope="col" className="px-3 py-3 font-semibold">{label}</th>)}
                </tr></thead>
                <tbody>{offers.map(offer => <tr key={offer.id} className="border-b border-black/5 dark:border-white/5">
                  <th scope="row" className="px-3 py-3 font-medium">{offer.name}</th>
                  {[offer.active, offer.proposed, offer.declined, offer.upsells].map((value, index) => <td key={index} className="px-3 py-3 tabular-nums">{value}</td>)}
                </tr>)}</tbody>
              </table>
            </div>
            <p className="text-[13px] leading-[21px] text-zinc-500">Contrats actifs à la date de consultation ; propositions, refus et montées en gamme sur les {days} derniers jours.</p>
          </div>}
      </section>
    </div>
  </main>;
}
