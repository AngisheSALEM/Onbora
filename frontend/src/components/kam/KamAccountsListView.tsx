"use client";

import React, { useState, useMemo, useEffect } from 'react';
import Link from 'next/link';
import KamAccountsTable from './KamAccountsTable';
import { fetchAPI } from '@/lib/api';
import { StrategicVisit } from './kamTypes';
import { useKamContext } from './KamContext';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import styles from './KamWorkspace.module.css';

interface KamAccountsListViewProps {
  visits: StrategicVisit[];
  searchQuery?: string;
  onSelectAccount: (visit: StrategicVisit) => void;
  onOpenBriefing: (visit: StrategicVisit) => void;
  onOpenDebrief: (visit: StrategicVisit) => void;
}

export default function KamAccountsListView({
  visits,
  onSelectAccount,
}: KamAccountsListViewProps) {
  const {
    searchQuery,
    loading: accountsLoading,
    error: accountsError,
    activeFilter,
    setFilterOptions,
    setFilterCategoryLabel,
  } = useKamContext();

  useEffect(() => {
    setFilterCategoryLabel('FILTRER PAR SEGMENT');
    setFilterOptions([
      { id: 'ALL', label: 'Tous les comptes', count: visits.length },
      { id: 'MINING', label: 'Mines & Énergie', count: visits.filter((v) => v.briefing?.industry?.toLowerCase().includes('mine') || v.briefing?.industry?.toLowerCase().includes('énerg')).length },
      { id: 'BANKING', label: 'Banques & Finance', count: visits.filter((v) => v.briefing?.industry?.toLowerCase().includes('banque') || v.briefing?.industry?.toLowerCase().includes('finan')).length },
      { id: 'OTHER', label: 'Autres secteurs', count: visits.filter((v) => !v.briefing?.industry?.toLowerCase().includes('mine') && !v.briefing?.industry?.toLowerCase().includes('banque')).length },
    ]);
  }, [visits, setFilterCategoryLabel, setFilterOptions]);

  const [summaryData, setSummaryData] = useState<{
    b2bCount: number | null;
    newPotentialsCount: number | null;
    signalsCount: number | null;
    renewalsCount: number | null;
    renewalsSubtitle: string;
    upsellCount: number | null;
    noActionCount: number | null;
    noActionSubtitle: string;
  }>({
    b2bCount: null,
    newPotentialsCount: null,
    signalsCount: null,
    renewalsCount: null,
    renewalsSubtitle: 'Dans les 90 prochains jours',
    upsellCount: null,
    noActionCount: null,
    noActionSubtitle: 'Depuis plus de 14 jours',
  });
  const [summaryError, setSummaryError] = useState('');
  const [summaryLoading, setSummaryLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    fetchAPI('/api/kam/portfolio-summary/')
      .then((data) => {
        if (!isMounted) return;
        if (!data?.summary_cards) throw new Error('Missing portfolio summary');
        if (data.summary_cards) {
          const sc = data.summary_cards;
          setSummaryData({
            b2bCount: sc.b2b_accounts?.count ?? sc.high_risk?.b2b_count ?? sc.high_risk?.total_count ?? null,
            newPotentialsCount: sc.b2b_accounts?.new_potentials_count ?? sc.high_risk?.new_potentials_count ?? null,
            signalsCount: sc.b2b_accounts?.signals_count ?? sc.high_risk?.signals_count ?? null,
            renewalsCount: sc.renewals?.count ?? 0,
            renewalsSubtitle: sc.renewals?.subtitle ?? 'Dans les 90 prochains jours',
            upsellCount: sc.upsell?.count ?? 0,
            noActionCount: sc.no_action?.count ?? 0,
            noActionSubtitle: sc.no_action?.subtitle ?? 'Depuis plus de 14 jours',
          });
        }
      })
      .catch(() => {
        if (isMounted) setSummaryError('Impossible de charger les indicateurs. Rechargez la page pour réessayer.');
      }).finally(() => {
        if (isMounted) setSummaryLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  const filteredAccounts = useMemo(() => {
    let list = visits;
    if (activeFilter === 'MINING') {
      list = list.filter((a) => a.briefing?.industry?.toLowerCase().includes('mine') || a.briefing?.industry?.toLowerCase().includes('énerg'));
    } else if (activeFilter === 'BANKING') {
      list = list.filter((a) => a.briefing?.industry?.toLowerCase().includes('banque') || a.briefing?.industry?.toLowerCase().includes('finan'));
    } else if (activeFilter === 'OTHER') {
      list = list.filter((a) => !a.briefing?.industry?.toLowerCase().includes('mine') && !a.briefing?.industry?.toLowerCase().includes('banque'));
    }

    if (!searchQuery.trim()) return list;
    const q = searchQuery.trim().toLowerCase();
    return list.filter((account) =>
      [account.account_name, account.briefing?.industry, account.contact_name, account.current_operator]
        .some((value) => value?.toLowerCase().includes(q))
    );
  }, [visits, searchQuery, activeFilter]);

  const accountCount = summaryData.b2bCount ?? visits.length;
  const metrics = [
    {
      href: '/kam/accounts/renewals',
      title: 'Renouvellements à surveiller',
      detail: summaryData.renewalsSubtitle,
      action: 'Voir les échéances',
      value: summaryData.renewalsCount,
      icon: Icons.Calendar,
      priority: true,
    },
    {
      href: '/kam/accounts/upsell',
      title: 'Opportunités d’upsell',
      detail: 'Comparateur et signaux',
      action: 'Voir les opportunités',
      value: summaryData.upsellCount,
      icon: Icons.TrendingUp,
    },
    {
      href: '/kam/accounts/no-action',
      title: 'Sans prochaine action',
      detail: summaryData.noActionSubtitle,
      action: 'Voir les comptes à relancer',
      value: summaryData.noActionCount,
      icon: Icons.Clock,
    },
  ];

  return (
    <div className={`${styles.workspace} flex min-w-0 flex-1 flex-col gap-6 overflow-y-auto bg-background p-5 sm:p-6 lg:p-8`}>
      <h1 className="text-golden-large-title font-bold tracking-tight text-foreground">Portefeuille</h1>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <section aria-labelledby="kam-portfolio-accounts" className="flex flex-col justify-between gap-8 rounded-2xl bg-[var(--kam-card)] p-6">
          <div>
            <h2 id="kam-portfolio-accounts" className="text-golden-headline font-semibold text-foreground">Comptes B2B</h2>
            <p className="mt-2 text-golden-hero font-bold tabular-nums tracking-tight text-foreground">{accountCount}</p>
            <Link href="/kam/accounts/all" className="mt-4 inline-flex min-h-11 items-center gap-2 rounded-lg text-golden-body-sm font-semibold text-foreground hover:underline focus-visible:underline">
              Voir tous les comptes <Icons.ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {[
              { href: '/kam/feed/leads', label: 'Nouveaux comptes potentiels', value: summaryData.newPotentialsCount },
              { href: '/kam/feed/portfolio', label: 'Signaux', value: summaryData.signalsCount },
            ].map(({ href, label, value }) => (
              <Link key={href} href={href} className="group flex min-h-11 flex-col items-start gap-1 rounded-lg text-[color:var(--kam-muted)]">
                <span className="flex items-center gap-1 text-golden-subhead font-medium group-hover:underline">
                  {label} <Icons.ArrowRight size={14} className="shrink-0" aria-hidden="true" />
                </span>
                <div className="text-golden-title font-semibold tabular-nums text-foreground">
                  {summaryLoading ? <SkeletonBox width={45} height={26} /> : value ?? '—'}
                </div>
              </Link>
            ))}
          </div>
        </section>

        <div className="grid gap-3">
          {metrics.map(({ href, title, detail, action, value, icon: MetricIcon, priority }) => (
            <Link
              key={href}
              href={href}
              className={`group flex items-start gap-3 rounded-2xl p-4 transition-colors sm:gap-4 ${priority ? styles.priority : 'bg-[var(--kam-card)] text-foreground hover:bg-[var(--kam-action-surface)]'}`}
            >
              <span className={`mt-0.5 flex size-10 shrink-0 items-center justify-center rounded-xl ${priority ? 'bg-[var(--kam-accent)] text-white' : 'bg-[var(--kam-action-surface)] text-[color:var(--kam-muted)]'}`}>
                <MetricIcon size={20} aria-hidden="true" />
              </span>
              <div className="min-w-0 flex-1">
                <h2 className="text-golden-body font-semibold">{title}</h2>
                <p className={`text-golden-subhead ${priority ? '' : 'text-[color:var(--kam-muted)]'}`}>{detail}</p>
                <span className="mt-2 inline-flex items-center gap-2 text-golden-subhead font-semibold group-hover:underline">
                  {action} <Icons.ArrowRight size={15} className="shrink-0" aria-hidden="true" />
                </span>
              </div>
              <div className="self-center text-golden-large-title font-bold tabular-nums">
                {summaryLoading ? <SkeletonBox width={36} height={32} /> : value ?? '—'}
              </div>
            </Link>
          ))}
        </div>
      </div>
      {summaryError && <p role="alert" className="text-golden-body-sm text-[color:var(--kam-muted)]">{summaryError}</p>}
      <section className="rounded-2xl bg-[var(--kam-card)] p-4 sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-golden-headline font-semibold text-foreground">Mes comptes B2B ({visits.length})</h2>
          <Link
            href="/kam/accounts/all"
            className={`${styles.priority} inline-flex min-h-11 items-center gap-2 rounded-lg px-4 text-golden-body-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2`}
          >
            Voir tous les comptes <Icons.ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
        <KamAccountsTable accounts={filteredAccounts.slice(0, 6)} loading={accountsLoading} error={accountsError} onSelectAccount={onSelectAccount} />
      </section>
    </div>
  );
}
