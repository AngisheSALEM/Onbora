'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { fetchAPI } from '@/lib/api';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import type { CorePortfolio, Focus } from './coreWorkspaceTypes';

const LINKS: [Exclude<Focus, ''>, string][] = [
  ['risk', 'Comptes à risque'], ['renewal', 'Échéances à traiter'], ['review', 'Comptes avec informations à valider'], ['incomplete', 'Dossiers à compléter'],
];

/** Entry point to the shared dossier, with the counts that call for an action. */
export default function CorePortfolioCard({ space = 'kam' }: { space?: string }) {
  const [counts, setCounts] = useState<CorePortfolio['focus_counts'] | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    const abort = new AbortController();
    fetchAPI('/api/ai/workspace/', { signal: abort.signal })
      .then((value: CorePortfolio) => { if (!abort.signal.aborted) setCounts(value.focus_counts); })
      .catch(() => { if (!abort.signal.aborted) setError(true); });
    return () => abort.abort();
  }, []);
  return <section aria-label="Intelligence commerciale" className="rounded-[26px] bg-white p-6 text-zinc-900 dark:bg-[#2F2C30] dark:text-zinc-100">
    <Link href={`/${space}/core`} className="flex min-h-11 items-center justify-between gap-4 rounded-2xl focus-visible:outline-2 focus-visible:outline-[#4F6CE8]">
      <span><span className="block text-[21px] font-semibold">Intelligence commerciale</span>
        <span className="mt-1 block text-[14px] text-zinc-500 dark:text-zinc-400">Suivi, preuves et points à compléter de chaque compte.</span></span><Icons.ArrowRight size={21} /></Link>
    {error ? <p role="alert" className="mt-4 text-[14px]">Les indicateurs sont indisponibles. Ouvrez l’espace pour réessayer.</p>
      : <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{LINKS.map(([focus, label]) => <Link key={focus} href={`/${space}/core?focus=${focus}`}
        className="rounded-2xl focus-visible:outline-2 focus-visible:outline-[#4F6CE8]">
        {counts ? <span className="block text-[26px] font-semibold tabular-nums">{counts[focus].toLocaleString('fr-FR')}</span> : <SkeletonBox height={39} width={80} />}
        <span className="block text-[13px] text-zinc-500 dark:text-zinc-400">{label}</span></Link>)}</div>}
  </section>;
}
