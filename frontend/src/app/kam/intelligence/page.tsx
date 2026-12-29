'use client';

import { useEffect, useState } from 'react';
import { fetchAPI } from '@/lib/api';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import PilotFeedbackForm from '@/components/kam/PilotFeedbackForm';

type Radar = { risk_level: string; action: string; days_without_action: number | null; incident_roots: number | null };
type Account = { id: number; name: string; radar: Radar };
type Coverage = { eligible: number; tracked: number; due: number; dead_letter: number; coverage_last_24h: number | null };
type Offer = { id: number; name: string; active: number | null; proposed: number | null; declined: number | null; won: number | null };
type Projection = {
  data_status?: string; count?: number; next_offset?: number | null; accounts?: Account[]; offers?: Offer[];
  company_count?: number; minimum_cohort?: number; coverage?: Coverage;
  items?: { enterprise_id: number; state: string; next_due: string; delay_reason: string }[];
  notifications?: { id: number; enterprise_id: number; delivered_at: string }[];
  selected_peer?: { id: number; name: string; similarity: number; coverage: number } | null;
};
const tabs = [{ key: 'portfolio', label: 'Radar' }, { key: 'watch', label: 'Veille' },
  { key: 'comparison', label: 'Comparatif' }, { key: 'sector', label: 'Secteurs' }] as const;
type Tab = typeof tabs[number]['key'];
const cell = 'px-3 py-4 text-[14px]';
const display = (value: number | null | undefined) => value == null ? 'Non établi' : value.toLocaleString('fr-FR');

export default function IntelligencePage() {
  const [tab, setTab] = useState<Tab>('portfolio');
  const [data, setData] = useState<Projection | null>(null);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [account, setAccount] = useState('');
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [scheduling, setScheduling] = useState(false);
  const [canSchedule, setCanSchedule] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams({ offset: String(offset) });
    if (account) query.set('enterprise_id', account);
    if (tab === 'comparison' && !account) return () => controller.abort();
    fetchAPI('/api/kam/intelligence/availability/', { signal: controller.signal })
      .then((availability: { enabled: boolean; can_schedule: boolean }) => {
        if (controller.signal.aborted) return;
        setCanSchedule(availability.can_schedule);
        if (!availability.enabled) throw new Error('rollout_unavailable');
        return fetchAPI(`/api/kam/intelligence/${tab}/?${query}`, { signal: controller.signal });
      })
      .then((result: Projection) => {
        if (controller.signal.aborted) return;
        setData(result);
        if (tab === 'portfolio') setAccounts(result.accounts ?? []);
      })
      .catch((failure: unknown) => { if (!controller.signal.aborted) setError(failure instanceof Error && failure.message === 'rollout_unavailable'
        ? 'Ce suivi n’est pas encore ouvert à votre portefeuille. Consultez votre administrateur.'
        : 'La lecture des données a échoué. Réessayez dans un instant.'); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [tab, account, offset, revision]);

  const refresh = () => { setLoading(true); setError(''); setRevision(value => value + 1); };
  const startWatch = async () => {
    setScheduling(true); setNotice('');
    try {
      await fetchAPI('/api/kam/intelligence/watch/', { method: 'POST', body: JSON.stringify({}) });
      setNotice('Les comptes dus sont planifiés selon le budget disponible.'); refresh();
    } catch { setNotice('La planification a échoué. Réessayez dans un instant.'); }
    finally { setScheduling(false); }
  };
  const chooseTab = (value: Tab) => {
    setTab(value); setOffset(0); setData(null); setError(''); setNotice(''); setLoading(value !== 'comparison' || !!account);
  };
  const empty = !data || data.data_status === 'insufficient_data' || (tab === 'portfolio' && !data.accounts?.length)
    || (tab === 'watch' && !data.coverage?.eligible);

  return <main className="min-w-0 flex-1 overflow-y-auto p-5 md:p-9">
    <div className="mx-auto max-w-[1280px] space-y-6">
      <header className="space-y-3">
        <h1 className="text-[34px] font-semibold">Suivi du portefeuille</h1>
        <p className="text-[16px] leading-[26px] text-zinc-600 dark:text-zinc-300">Incidents, veille et indicateurs issus des dossiers vérifiés.</p>
      </header>
      <nav aria-label="Vues du portefeuille" className="flex flex-wrap gap-2">
        {tabs.map(item => <button key={item.key} onClick={() => chooseTab(item.key)} aria-current={tab === item.key ? 'page' : undefined}
          className={`min-h-11 rounded-full px-5 text-[14px] focus-visible:outline-2 focus-visible:outline-[#4F6CE8] ${tab === item.key ? 'bg-[#4F6CE8] text-white' : 'bg-white dark:bg-[#2F2C30]'}`}>{item.label}</button>)}
      </nav>
      {tab === 'comparison' && <label className="grid max-w-lg gap-2 text-[14px]">Compte à comparer
        <select value={account} onChange={event => { setAccount(event.target.value); setData(null); setLoading(!!event.target.value); setError(''); }}
          className="min-h-11 rounded-full bg-white px-4 dark:bg-[#2F2C30]">
          <option value="">Choisir un compte du radar</option>
          {accounts.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        {!accounts.length && <span className="text-[13px]">Consultez le radar pour sélectionner les comptes visibles.</span>}
      </label>}
      {tab === 'watch' && canSchedule && <button disabled={scheduling} onClick={startWatch}
        className="min-h-11 rounded-full bg-[#4F6CE8] px-5 text-[14px] text-white disabled:opacity-50">Planifier les comptes dus</button>}
      {notice && <p role="status" className="text-[14px] leading-[22px]">{notice}</p>}
      <section aria-live="polite" aria-busy={loading || scheduling} className="space-y-5">
        {loading || scheduling ? <div className="space-y-4"><SkeletonBox height={80} /><SkeletonBox height={240} /></div>
          : error ? <div role="alert" className="space-y-4"><p>{error}</p><button onClick={refresh} className="min-h-11 rounded-full bg-[#4F6CE8] px-5 text-white">Réessayer</button></div>
          : empty ? <div className="space-y-3 rounded-[26px] bg-white p-7 dark:bg-[#2F2C30]">
            <Icons.FileText size={26} />
            <h2 className="text-[21px] font-semibold">Données insuffisantes</h2>
            <p className="text-[14px] leading-[22px]">{tab === 'comparison' ? 'Choisissez un compte. Un pair est proposé uniquement si ses attributs vérifiés sont comparables.' :
              tab === 'sector' ? `Les indicateurs exigent une population suivie d’au moins ${data?.minimum_cohort ?? 5} entreprises. Les cellules de faible effectif restent masquées.` :
                'Complétez les dossiers et le suivi pour disposer de preuves exploitables.'}</p>
          </div> : <>
            {tab === 'portfolio' && <DataTable columns={['Compte', 'Risque observé', 'Incidents racines', 'Action prioritaire']}
              rows={(data?.accounts ?? []).map(item => [item.name, item.radar.risk_level === 'UNKNOWN' ? 'À établir' : item.radar.risk_level,
                display(item.radar.incident_roots), item.radar.action])} />}
            {tab === 'portfolio' && !!data?.accounts?.length && <PilotFeedbackForm accounts={data.accounts} />}
            {tab === 'watch' && data?.coverage && <>
              <p className="text-[14px] leading-[22px]">{data.coverage.tracked} / {data.coverage.eligible} comptes suivis · {data.coverage.due} dus · {data.coverage.dead_letter} en échec à reprendre.</p>
              <p className="text-[13px]">Couverture réussie sur 24 h : {data.coverage.coverage_last_24h == null ? 'Non établie' : `${Math.round(data.coverage.coverage_last_24h * 100)} %`}.</p>
              <DataTable columns={['Compte', 'État', 'Prochaine échéance']} rows={(data.items ?? []).map(row => [String(row.enterprise_id), row.state, new Date(row.next_due).toLocaleString('fr-FR')])} />
              <p className="text-[13px]">{data.notifications?.length ?? 0} notifications de nouvelles preuves disponibles.</p>
            </>}
            {tab === 'comparison' && data?.selected_peer && <div className="space-y-3 rounded-[26px] bg-white p-7 dark:bg-[#2F2C30]">
              <h2 className="text-[21px] font-semibold">{data.selected_peer.name}</h2>
              <p className="text-[14px]">Similarité : {Math.round(data.selected_peer.similarity * 100)} % · Couverture : {Math.round(data.selected_peer.coverage * 100)} %.</p>
              <p className="text-[13px] leading-[21px]">La comparaison décrit les attributs documentés. Elle ne prédit aucune issue commerciale.</p>
            </div>}
            {tab === 'sector' && <>
              <p className="text-[14px]">{data?.company_count} comptes autorisés · Flux sur 90 jours ; stock actif à la date de consultation.</p>
              <DataTable columns={['Offre', 'Actifs vérifiés', 'Propositions', 'Refus', 'Gains']} rows={(data?.offers ?? []).map(row => [row.name, display(row.active), display(row.proposed), display(row.declined), display(row.won)])} />
              <p className="text-[13px] leading-[21px]">Non établi : suivi incomplet ou population trop faible. Un clic du KAM ne confirme aucune proposition ni adoption client.</p>
            </>}
          </>}
        {(offset > 0 || data?.next_offset != null) && <div className="flex gap-3">
          <button onClick={() => { setOffset(value => Math.max(0,value-50)); setLoading(true); }} disabled={offset === 0} className="min-h-11 rounded-full bg-white px-5 text-[14px] dark:bg-[#2F2C30] disabled:opacity-50">Précédent</button>
          {data?.next_offset != null && <button onClick={() => { setOffset(data.next_offset!); setLoading(true); }} className="min-h-11 rounded-full bg-white px-5 text-[14px] dark:bg-[#2F2C30]">Suivant</button>}
        </div>}
      </section>
    </div>
  </main>;
}

function DataTable({ columns, rows }: { columns: string[]; rows: string[][] }) {
  return <div className="overflow-x-auto rounded-[26px] bg-white p-5 dark:bg-[#2F2C30]">
    <table className="w-full text-left"><caption className="sr-only">Suivi des comptes et preuves disponibles</caption>
      <thead><tr className="border-b border-black/10 dark:border-white/10">{columns.map(label => <th key={label} scope="col" className={cell}>{label}</th>)}</tr></thead>
      <tbody>{rows.map((row, index) => <tr key={index} className="border-b border-black/5 dark:border-white/5">{row.map((value, column) => <td key={column} className={cell}>{value}</td>)}</tr>)}</tbody>
    </table>
  </div>;
}
