'use client';
import { useEffect, useState } from 'react';
import { fetchAPI } from '@/lib/api';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { Icons } from '@/components/shared/Icons';
import { CompletenessBar, LevelBadge, surface } from './CoreAccountCards';
import CoreAccountDetails from './CoreAccountDetails';
import { STAGE_LABELS, type CoreAccountRow, type CorePortfolio, type Focus } from './coreWorkspaceTypes';

const PAGE = 25;
const button = 'min-h-11 rounded-full px-5 text-[14px] focus-visible:outline-2 focus-visible:outline-[#4F6CE8]';
const INDICATORS = [
  ['accounts', 'Comptes suivis'], ['risk_accounts', 'Comptes à risque'], ['to_review', 'Informations publiques à valider'],
  ['declared_facts', 'Informations déclarées'], ['installed_services', 'Services installés vérifiés'], ['confirmed_needs', 'Besoins confirmés'],
] as const;
const FILTERS: [Focus, string][] = [['', 'Tous'], ['risk', 'À risque'], ['renewal', 'Échéance à traiter'], ['review', 'À valider'], ['incomplete', 'À compléter']];

function AccountRow({ row, active, onSelect }: { row: CoreAccountRow; active: boolean; onSelect: () => void }) {
  return <li><button onClick={onSelect} aria-pressed={active} className={`w-full rounded-2xl p-4 text-left focus-visible:outline-2 focus-visible:outline-[#4F6CE8] ${active
    ? 'bg-[#F6F5F2] dark:bg-[#242124]' : 'hover:bg-[#F6F5F2]/60 dark:hover:bg-[#242124]/60'}`}>
    <span className="flex items-start justify-between gap-3"><span className="text-[16px] font-semibold">{row.name}</span><LevelBadge level={row.tracking.level} /></span>
    <span className="mt-1 block text-[13px] leading-[21px] text-zinc-500 dark:text-zinc-400">{[STAGE_LABELS[row.stage ?? ''] ?? 'À qualifier', row.sector, row.city].filter(Boolean).join(' · ')}</span>
    {row.tracking.signals[0] && <span className="mt-1 block text-[13px] leading-[21px]">{row.tracking.signals[0].label}</span>}
    <span className="mt-3 block"><CompletenessBar value={row.completeness} /></span>
    <span className="mt-2 block text-[13px] text-zinc-500 dark:text-zinc-400">{row.completeness.known} sur {row.completeness.total} renseignées{row.to_review > 0 ? ` · ${row.to_review} à valider` : ''}</span>
  </button></li>;
}

export default function CoreWorkspaceView({ initialFocus = '', initialAccount = null }: { initialFocus?: Focus; initialAccount?: number | null }) {
  const [data, setData] = useState<CorePortfolio | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(initialAccount);
  const [query, setQuery] = useState('');
  const [focus, setFocus] = useState<Focus>(initialFocus);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const abort = new AbortController();
    const timer = setTimeout(() => {
      fetchAPI(`/api/ai/workspace/?q=${encodeURIComponent(query)}&offset=${offset}&focus=${focus}`, { signal: abort.signal })
        .then((value: CorePortfolio) => { if (!abort.signal.aborted) { setData(value); setError(false); } })
        .catch(() => { if (!abort.signal.aborted) setError(true); });
    }, 200);
    return () => { clearTimeout(timer); abort.abort(); };
  }, [query, offset, focus, revision]);

  const reload = () => { setData(null); setError(false); setRevision(value => value + 1); };
  const applyFocus = (value: Focus) => { setFocus(value); setOffset(0); setSelectedId(null); };
  // The most urgent account opens first, so the dossier is never an empty panel.
  const current = selectedId ?? data?.accounts[0]?.id ?? null;

  return <main className="min-w-0 flex-1 overflow-y-auto bg-[#F6F5F2] p-5 text-zinc-900 dark:bg-[#242124] dark:text-zinc-100 md:p-8"><div className="mx-auto max-w-[1400px] space-y-6">
    <header className="flex flex-wrap items-start justify-between gap-4">
      <div><h1 className="text-[34px] font-semibold leading-[55px]">Intelligence commerciale</h1>
        <p className="text-[16px] leading-[26px] text-zinc-500 dark:text-zinc-400">Un dossier commun pour préparer, qualifier et suivre chaque compte.</p></div>
      <button className={`${button} bg-white dark:bg-[#2F2C30]`} onClick={reload}>Actualiser</button>
    </header>
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6">{INDICATORS.map(([key, label]) => <section key={key} aria-label={label} className={surface}>
      <p className="text-[13px] text-zinc-500 dark:text-zinc-400">{label}</p>
      {data ? <p className="mt-2 text-[34px] font-semibold tabular-nums">{data.summary[key].toLocaleString('fr-FR')}</p> : <SkeletonBox className="mt-2" height={51} />}
    </section>)}</div>
    {error ? <div role="alert" className={surface}><p className="text-[14px]">Le suivi est indisponible ou n’est pas ouvert à votre portefeuille. Vérifiez votre connexion, puis réessayez.</p>
      <button className={`${button} mt-3 bg-[#4F6CE8] text-white`} onClick={reload}>Réessayer</button></div>
    : <div className="grid items-start gap-6 xl:grid-cols-[minmax(300px,5fr)_minmax(0,8fr)]">
      <section aria-label="Comptes" className={surface}>
        <label className="block text-[13px]" htmlFor="core-account-search">Rechercher un compte</label>
        <div className="mt-3 flex items-center gap-3 rounded-full bg-[#F6F5F2] px-4 focus-within:outline-2 focus-within:outline-[#4F6CE8] dark:bg-[#242124]"><Icons.Search size={16} className="shrink-0 text-zinc-400" />
          <input id="core-account-search" value={query} onChange={event => { setQuery(event.target.value); setOffset(0); setSelectedId(null); }} placeholder="Entreprise, ville ou secteur"
            className="min-h-11 w-full border-0 bg-transparent text-[14px]" /></div>
        <div role="group" aria-label="Filtrer les comptes" className="mt-4 flex flex-wrap gap-2">{FILTERS.map(([value, label]) => <button key={value} aria-pressed={focus === value} onClick={() => applyFocus(value)}
          className={`min-h-11 rounded-full px-4 text-[13px] focus-visible:outline-2 focus-visible:outline-[#4F6CE8] ${focus === value ? 'bg-[#4F6CE8] text-white' : 'bg-[#F6F5F2] dark:bg-[#242124]'}`}>
          {label}{data ? ` ${(value ? data.focus_counts[value] : data.summary.accounts).toLocaleString('fr-FR')}` : ''}</button>)}</div>
        {!data ? <div aria-busy="true" className="mt-5 space-y-4"><SkeletonBox height={110} /><SkeletonBox height={110} /><SkeletonBox height={110} /></div>
          : !data.accounts.length ? <div className="py-8 text-[14px] leading-[23px]"><Icons.Building size={26} /><p className="mt-3">Aucun compte ne correspond à cette sélection dans votre portefeuille.</p>
            <button className={`${button} mt-3 bg-[#F6F5F2] dark:bg-[#242124]`} onClick={() => { setQuery(''); applyFocus(''); }}>Afficher tous les comptes</button></div>
          : <ul className="mt-4 space-y-2">{data.accounts.map(row => <AccountRow key={row.id} row={row} active={current === row.id} onSelect={() => setSelectedId(row.id)} />)}</ul>}
        {data && data.total > PAGE && <div className="mt-4 flex items-center justify-between text-[13px]">
          <button disabled={!offset} className={`${button} disabled:opacity-40`} onClick={() => { setOffset(Math.max(0, offset - PAGE)); setSelectedId(null); }}>Précédent</button>
          <span className="tabular-nums">{offset + 1} à {Math.min(offset + PAGE, data.total)} sur {data.total.toLocaleString('fr-FR')}</span>
          <button disabled={data.next_offset === null} className={`${button} disabled:opacity-40`} onClick={() => { setOffset(data.next_offset ?? 0); setSelectedId(null); }}>Suivant</button></div>}
      </section>
      {current !== null ? <CoreAccountDetails key={`${current}:${revision}`} accountId={current} />
        : data && <section className={surface}><Icons.FileText size={26} /><p className="mt-3 text-[14px]">Sélectionnez un compte pour consulter son dossier.</p></section>}
    </div>}
  </div></main>;
}
