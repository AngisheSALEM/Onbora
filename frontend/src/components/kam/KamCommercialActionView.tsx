"use client";

import React, { useEffect, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { fetchAPI } from '@/lib/api';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { Icons } from '@/components/shared/Icons';
import { useKamContext } from './KamContext';
import KamLeadIdentity, { publicWebsite } from './KamLeadIdentity';
import KamAddToPortfolioButton from './KamAddToPortfolioButton';
import KamCompanySheetButton from './KamCompanySheetButton';
import type { KamLeadContact } from './kamTypes';
import styles from './KamCommercialActionView.module.css';

interface CommercialAction {
  company_name: string;
  interest_reason: string;
  recommended_solution: string;
  next_action: string;
  recorded_offer: string;
  profile: {
    location: string;
    address: string;
    website: string;
    sector: string;
    photo_url: string;
    contacts: KamLeadContact[];
    activity_label: string;
    title: string;
    summary: string;
    source_url: string;
  };
  offer_opportunities: Array<{
    name: string;
    reason: string;
    question: string;
    source_url: string;
    evidence?: string;
    evidence_url?: string;
  }>;
  can_add_to_portfolio: boolean;
  is_in_portfolio: boolean;
}

export default function KamCommercialActionView({ newsId }: { newsId: string }) {
  const router = useRouter();
  const pathname = usePathname();
  const { loadAssignedAccounts } = useKamContext();
  const [data, setData] = useState<CommercialAction | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [adding, setAdding] = useState(false);
  const [added, setAdded] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);
  const returnHref = pathname?.startsWith('/kam/feed/leads') ? '/kam/feed/leads' : '/kam/feed/portfolio';

  const source = data ? publicWebsite(data.profile.source_url) : null;
  const activityTitle = data?.profile.title.replace(/^\[.*?\]\s*/, '').trim();
  const surface = 'rounded-xl bg-[#F6F5F2] p-5 dark:bg-[#2F2C30] sm:p-7';
  const sectionTitle = 'text-golden-headline font-semibold text-foreground';
  const body = 'break-words text-golden-body text-zinc-700 dark:text-zinc-200';

  const handleReturn = () => {
    if (added) void loadAssignedAccounts();
    router.push(returnHref);
  };

  const handleAddToPortfolio = async () => {
    if (adding || !data?.can_add_to_portfolio) return;
    setAdding(true);
    setAddError(null);
    try {
      const result = await fetchAPI(`/api/kam/feed/${encodeURIComponent(newsId)}/convert/`, { method: 'POST' });
      if (!result?.enterprise_id) throw new Error('Conversion non confirmée');
      setData((current) => current ? { ...current, can_add_to_portfolio: false, is_in_portfolio: true } : current);
      setAdded(true);
    } catch {
      setAddError('L’ajout au portefeuille n’a pas abouti. Vérifiez votre connexion et réessayez.');
    } finally {
      setAdding(false);
    }
  };

  useEffect(() => {
    let active = true;
    fetchAPI(`/api/kam/feed/${encodeURIComponent(newsId)}/commercial-action/`)
      .then((result: CommercialAction) => { if (active) setData(result); })
      .catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [newsId, attempt]);

  return (
    <div className="flex-1 min-w-0 overflow-y-auto px-5 py-8 sm:px-8 lg:px-12">
      <article className="mx-auto w-full max-w-[960px] pb-12">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <button type="button" onClick={handleReturn} className="min-h-11 rounded-lg px-3 py-2 text-[14px] leading-[22px] font-medium text-zinc-600 dark:text-zinc-300 hover:bg-black/5 dark:hover:bg-white/5 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#4F6CE8]">Retour</button>
          {data && returnHref === '/kam/feed/leads' && <KamCompanySheetButton id={newsId} name={data.company_name} />}
          {data?.can_add_to_portfolio && (
            <KamAddToPortfolioButton pending={adding} onClick={handleAddToPortfolio} />
          )}
          {data?.is_in_portfolio && (
            <span role="status" className="inline-flex items-center gap-2 text-golden-body-sm text-zinc-700 dark:text-zinc-200">
              <Icons.CheckCircle size={16} aria-hidden="true" /> Au portefeuille
            </span>
          )}
        </div>
        {addError && <p role="alert" className="mb-4 text-[14px] leading-[22px] text-zinc-700 dark:text-zinc-300">{addError}</p>}
        {failed ? (
          <div className="text-[16px] leading-[26px] text-zinc-700 dark:text-zinc-200">
            <p>Les informations commerciales sont indisponibles. Vérifiez votre connexion puis réessayez.</p>
            <button type="button" onClick={() => { setFailed(false); setAttempt((value) => value + 1); }} className="mt-4 min-h-11 rounded-lg bg-[#4F6CE8] px-4 text-white cursor-pointer">Réessayer</button>
          </div>
        ) : !data ? (
          <div role="status" aria-label="Chargement du détail" className="space-y-5">
            <SkeletonBox width="65%" height={40} />
            {[0, 1, 2].map((index) => (
              <div key={index} className="rounded-xl bg-[#F6F5F2] dark:bg-[#2F2C30] p-6 sm:p-8 space-y-4">
                <SkeletonBox width="35%" height={16} />
                <SkeletonBox width="90%" height={26} />
                <SkeletonBox width="65%" height={26} />
              </div>
            ))}
          </div>
        ) : (
          <div className={`${styles.slideIn} space-y-4`}>
            <header className={surface}>
              <p className="mb-4 text-golden-subhead font-medium text-zinc-600 dark:text-zinc-400">Détail</p>
              <KamLeadIdentity
                name={data.company_name}
                location={data.profile.location}
                address={data.profile.address}
                website={data.profile.website}
                sector={data.profile.sector}
                photo={data.profile.photo_url}
                contacts={data.profile.contacts}
                detail
              />
            </header>

            <section className={`${surface} space-y-3`}>
              <h2 className={sectionTitle}>{data.profile.activity_label}</h2>
              {activityTitle && <p className={`${body} font-semibold`}>{activityTitle}</p>}
              {data.profile.summary && data.profile.summary.trim() !== activityTitle && (
                <p className={body}>{data.profile.summary}</p>
              )}
              {source && (
                <a href={source.href} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center gap-2 text-golden-subhead text-foreground underline underline-offset-4 focus-visible:outline-2">
                  Consulter la source <Icons.ExternalLink size={14} aria-hidden="true" />
                </a>
              )}
            </section>

            {data.interest_reason && (
              <section className={`${surface} space-y-3`}>
                <h2 className={sectionTitle}>Angle commercial</h2>
                <p className={body}>{data.interest_reason}</p>
              </section>
            )}

            <section className={`${surface} space-y-4`}>
              <h2 className={sectionTitle}>Pourquoi nos offres pourraient l’intéresser</h2>
              {data.recorded_offer && (
                <p className={body}><strong>Offre déjà recommandée</strong> · {data.recorded_offer}</p>
              )}
              {data.offer_opportunities.length > 0 ? (
                <ul className="space-y-5">
                  {data.offer_opportunities.map((offer) => {
                    const offerSource = publicWebsite(offer.source_url);
                    const evidenceSource = publicWebsite(offer.evidence_url || '');
                    return (
                      <li key={offer.name} className="space-y-1">
                        <h3 className="text-golden-body font-semibold text-foreground">
                          {offerSource ? (
                            <a href={offerSource.href} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center gap-2 underline underline-offset-4 focus-visible:outline-2">
                              {offer.name} <Icons.ExternalLink size={14} className="shrink-0" aria-hidden="true" />
                            </a>
                          ) : offer.name}
                        </h3>
                        <p className={body}>{offer.reason}</p>
                        {offer.evidence && (
                          <p className="break-words text-golden-body-sm text-zinc-700 dark:text-zinc-200">
                            <strong>Élément relevé</strong> · {offer.evidence}{' '}
                            {evidenceSource && (
                              <a href={evidenceSource.href} target="_blank" rel="noopener noreferrer" className="font-medium underline underline-offset-4 focus-visible:outline-2">Source</a>
                            )}
                          </p>
                        )}
                        <p className="text-golden-body-sm text-zinc-700 dark:text-zinc-200">
                          <strong>À vérifier</strong> · {offer.question}
                        </p>
                      </li>
                    );
                  })}
                </ul>
              ) : !data.recorded_offer && (
                <p className={body}>{data.recommended_solution}</p>
              )}
            </section>

            <section className={`${surface} space-y-3`}>
              <h2 className={sectionTitle}>Prochaine action</h2>
              <p className={body}>{data.next_action}</p>
            </section>
          </div>
        )}
      </article>
    </div>
  );
}
