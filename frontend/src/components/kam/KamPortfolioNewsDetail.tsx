"use client";

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { fetchAPI } from '@/lib/api';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { publicWebsite } from './KamLeadIdentity';

interface PortfolioNewsDetail {
  company_name: string;
  recorded_offer: string;
  signal: {
    account_id: number | null;
    sector: string;
    location: string;
    category: string;
    intensity: string;
    score: number;
    title: string;
    summary: string;
    published_at: string;
    added_at?: string;
    source_published_at?: string | null;
    source_name: string;
    source_url: string;
    impact: string;
    next_action: string;
  };
}

const surface = 'rounded-2xl bg-[#F6F5F2] p-5 dark:bg-[#2F2C30] sm:p-7';
const sectionTitle = 'text-golden-headline font-semibold text-foreground';
const body = 'break-words whitespace-pre-line text-golden-body text-zinc-700 dark:text-zinc-200';
const actionLink = 'inline-flex min-h-11 w-fit items-center gap-2 rounded-lg font-semibold text-golden-body-sm focus-visible:outline-2 focus-visible:outline-offset-2';
const dateFormat = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeZone: 'Africa/Kinshasa' });

export default function KamPortfolioNewsDetail({ newsId }: { newsId: string }) {
  const [data, setData] = useState<PortfolioNewsDetail | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    fetchAPI(`/api/kam/feed/${encodeURIComponent(newsId)}/commercial-action/`, { signal: controller.signal })
      .then((result: PortfolioNewsDetail) => {
        if (!result.signal) throw new Error('Signal indisponible');
        if (!controller.signal.aborted) setData(result);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [newsId, attempt]);

  const signal = data?.signal;
  const source = signal ? publicWebsite(signal.source_url) : null;
  const accountHref = signal?.account_id ? `/kam/briefing?id=account-${signal.account_id}` : null;

  return (
    <div className="min-w-0 flex-1 overflow-y-auto px-5 py-6 sm:px-8 lg:px-12">
      <article className="mx-auto w-full max-w-[1040px] space-y-4 pb-12">
        <Link href="/kam/feed/portfolio" className={`${actionLink} text-zinc-700 hover:underline dark:text-zinc-200`}>
          <Icons.ArrowLeft size={16} aria-hidden="true" /> Retour aux actualités
        </Link>

        {failed ? (
          <section className={`${surface} space-y-3`} role="alert">
            <h1 className={sectionTitle}>Actualité indisponible</h1>
            <p className={body}>Réessayez pour charger le signal et les informations du compte.</p>
            <button type="button" onClick={() => { setFailed(false); setAttempt((value) => value + 1); }} className={`${actionLink} px-4 cursor-pointer bg-[#4F6CE8] text-white`}>Réessayer</button>
          </section>
        ) : !data || !signal ? (
          <div className={`${surface} space-y-4`} role="status" aria-label="Chargement de l’actualité">
            <SkeletonBox width="32%" height={14} />
            <SkeletonBox width="75%" height={34} />
            <SkeletonBox width="92%" height={26} />
            <SkeletonBox width="65%" height={26} />
          </div>
        ) : (
          <>
            <header className={`${surface} space-y-4`}>
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-golden-subhead text-zinc-600 dark:text-zinc-300">
                <span className="font-semibold">{signal.category}</span>
                {signal.source_published_at ? (
                  <span>Publié le <time dateTime={signal.source_published_at}>{dateFormat.format(new Date(signal.source_published_at))}</time></span>
                ) : signal.added_at && (
                  <span>Ajouté au fil le <time dateTime={signal.added_at}>{dateFormat.format(new Date(signal.added_at))}</time></span>
                )}
                {signal.score > 0 && <span>{signal.intensity} · {signal.score} %</span>}
              </div>
              <h1 className="break-words text-golden-title font-semibold tracking-tight text-foreground sm:text-golden-large-title">{signal.title}</h1>
              {signal.summary && <p className={body}>{signal.summary}</p>}
              {source && (
                <a href={source.href} target="_blank" rel="noopener noreferrer" className={`${actionLink} text-foreground underline underline-offset-4`}>
                  {signal.source_name ? `Source · ${signal.source_name}` : 'Consulter la source'}
                  <Icons.ExternalLink size={14} aria-hidden="true" />
                </a>
              )}
            </header>

            <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
              <section className={`${surface} space-y-3`}>
                <h2 className={sectionTitle}>Impact pour le compte</h2>
                <p className={body}>{signal.impact || 'L’impact commercial de ce signal reste à confirmer.'}</p>
                {data.recorded_offer && <p className={body}><strong>Offre liée au signal</strong> · {data.recorded_offer}</p>}
                {signal.next_action && (
                  <div className="space-y-1 pt-2">
                    <h3 className="text-golden-body-sm font-semibold text-foreground">Prochaine action</h3>
                    <p className={body}>{signal.next_action}</p>
                  </div>
                )}
              </section>

              <section className={`${surface} space-y-3`}>
                <h2 className={sectionTitle}>Compte concerné</h2>
                <p className="break-words text-golden-body font-semibold text-foreground">{data.company_name}</p>
                {(signal.location || signal.sector) && (
                  <p className="text-golden-body-sm text-zinc-700 dark:text-zinc-200">{[signal.location, signal.sector].filter(Boolean).join(' · ')}</p>
                )}
                {accountHref && (
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                    <Link href={accountHref} className={`${actionLink} bg-[#4F6CE8] px-3 text-white hover:bg-[#3E5AC8]`}>
                      Consulter le compte <Icons.ArrowRight size={15} aria-hidden="true" />
                    </Link>
                    <Link href={`${accountHref}&tab=compare`} className={`${actionLink} text-foreground hover:underline`}>Comparer</Link>
                  </div>
                )}
              </section>
            </div>
          </>
        )}
      </article>
    </div>
  );
}
