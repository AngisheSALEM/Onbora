"use client";

import React, { useState, useMemo, useEffect } from 'react';
import Link from 'next/link';
import CorePortfolioCard from './CorePortfolioCard';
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

const directoryLinkClass = 'inline-flex min-h-11 items-center gap-1 text-golden-body-sm text-[color:var(--kam-muted)] hover:underline focus-visible:outline-2 focus-visible:outline-offset-2';
const watermarkClass = 'pointer-events-none absolute inset-y-0 bg-contain bg-center bg-no-repeat opacity-[0.09] mix-blend-multiply grayscale dark:mix-blend-screen dark:invert';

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
    upsellCount: number | null;
    noActionCount: number | null;
  }>({
    b2bCount: null,
    newPotentialsCount: null,
    signalsCount: null,
    renewalsCount: null,
    upsellCount: null,
    noActionCount: null,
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
            upsellCount: sc.upsell?.count ?? 0,
            noActionCount: sc.no_action?.count ?? 0,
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
      illustration: '/illustrations/kam/portfolio-renewals.webp',
      value: summaryData.renewalsCount,
    },
    {
      href: '/kam/accounts/upsell',
      title: 'Opportunités d’upsell',
      illustration: '/illustrations/kam/portfolio-upsell.webp',
      value: summaryData.upsellCount,
    },
    {
      href: '/kam/accounts/no-action',
      title: 'Sans prochaine action',
      illustration: '/illustrations/kam/portfolio-no-action.webp',
      value: summaryData.noActionCount,
    },
  ];

  return (
    <div className={`${styles.workspace} flex min-w-0 flex-1 flex-col gap-6 overflow-y-auto bg-background p-5 sm:p-6 lg:p-8`}>
      <h1 className="text-golden-large-title font-bold tracking-tight text-foreground">Portefeuille</h1>
      <CorePortfolioCard />

      <div className="grid gap-4 xl:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <section aria-labelledby="kam-portfolio-accounts" className="relative isolate flex flex-col justify-between gap-8 overflow-hidden rounded-2xl bg-[var(--surface-secondary)] p-6">
          <div aria-hidden="true" className={`${watermarkClass} right-[7%] w-[48%] bg-[url('/illustrations/kam/portfolio-contract.webp')]`} />
          <div className="relative">
            <div className="flex flex-wrap items-center justify-between gap-x-4">
              <h2 id="kam-portfolio-accounts" className="text-golden-body-sm font-normal text-[color:var(--kam-muted)]">Comptes B2B</h2>
              <Link href="/kam/accounts/all" className={directoryLinkClass}>
                Voir tous les {accountCount} comptes <Icons.ArrowRight size={14} aria-hidden="true" />
              </Link>
            </div>
            <p className="text-golden-hero font-bold tabular-nums tracking-tight text-[color:var(--kam-accent-text)]">{accountCount}</p>
          </div>
          <div className="relative grid grid-cols-2 gap-4">
            {[
              { href: '/kam/feed/leads', label: 'Nouveaux comptes potentiels', value: summaryData.newPotentialsCount },
              { href: '/kam/feed/portfolio', label: 'Signaux', value: summaryData.signalsCount },
            ].map(({ href, label, value }) => (
              <Link key={href} href={href} className="group flex min-h-11 flex-col items-start gap-1 rounded-lg text-[color:var(--kam-muted)]">
                <span className="text-golden-body-sm group-hover:underline">{label}</span>
                <div className="text-golden-title font-semibold tabular-nums text-foreground">
                  {summaryLoading ? <SkeletonBox width={45} height={26} /> : value ?? '—'}
                </div>
              </Link>
            ))}
          </div>
        </section>

        <div className="grid gap-3">
          {metrics.map(({ href, title, illustration, value }) => (
            <Link
              key={href}
              href={href}
              className="group relative isolate grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 overflow-hidden rounded-2xl bg-[var(--surface-primary)] p-4 text-[color:var(--kam-muted)] transition-colors hover:bg-[var(--surface-secondary)]"
            >
              <div
                aria-hidden="true"
                className={`${watermarkClass} right-[10%] w-[56%]`}
                style={{ backgroundImage: `url(${illustration})`, backgroundSize: 'auto 135%' }}
              />
              <h2 className="relative col-span-2 text-golden-body-sm font-normal">{title}</h2>
              <div className="relative text-golden-title font-semibold tabular-nums text-foreground">
                {summaryLoading ? <SkeletonBox width={36} height={26} /> : value ?? '—'}
              </div>
              <span className="relative inline-flex items-center gap-1 justify-self-end text-golden-body-sm group-hover:underline">
                Voir <Icons.ArrowRight size={14} aria-hidden="true" />
              </span>
            </Link>
          ))}
        </div>
      </div>
      {summaryError && <p role="alert" className="text-golden-body-sm text-[color:var(--kam-muted)]">{summaryError}</p>}
      <section className="rounded-2xl bg-[var(--surface-primary)] p-4 sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-golden-body font-semibold text-foreground">Mes comptes B2B ({visits.length})</h2>
          <Link
            href="/kam/accounts/all"
            aria-label="Voir tous les comptes B2B"
            className={`${directoryLinkClass} font-medium`}
          >
            Voir tout
          </Link>
        </div>
        <KamAccountsTable accounts={filteredAccounts.slice(0, 6)} loading={accountsLoading} error={accountsError} onSelectAccount={onSelectAccount} />
      </section>
    </div>
  );
}
