"use client";

import React, { useState, useMemo, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useKamContext } from '@/components/kam/KamContext';
import { Icons } from '@/components/shared/Icons';
import { fetchAPI } from '@/lib/api';
import { renewalLabel } from '@/components/kam/coreWorkspaceTypes';

interface RenewalAccountRow {
  id: string;
  name: string;
  industry: string;
  renewalDate: string;
  daysRemaining: number;
  activeService: string;
  monthlyRevenue: string;
  status: string;
  accountId: string;
}

export default function RenewalsDetailPage() {
  const router = useRouter();
  const { searchQuery, activeFilter, setActiveFilter, setFilterOptions, setFilterCategoryLabel } = useKamContext();
  const [loadError, setLoadError] = useState('');
  const [apiAccounts, setApiAccounts] = useState<RenewalAccountRow[] | null>(null);

  useEffect(() => {
    let isMounted = true;
    fetchAPI('/api/kam/churn-radar/renewals/')
      .then((data) => {
        if (!isMounted || !Array.isArray(data)) return;
        setApiAccounts(data);
      })
      .catch((err) => {
        setLoadError('Impossible de charger les comptes. Réessayez plus tard.');
      });
    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    setActiveFilter('ALL');
    setFilterCategoryLabel('ÉCHÉANCE DU CONTRAT');
    const urgentCount = (apiAccounts ?? []).filter((a) => a.daysRemaining <= 45).length;
    const standardCount = (apiAccounts ?? []).filter((a) => a.daysRemaining > 45).length;
    setFilterOptions([
      { id: 'ALL', label: 'Toutes les échéances', count: (apiAccounts ?? []).length },
      { id: 'URGENT', label: 'Dépassées ou sous 45 jours', count: urgentCount },
      { id: 'STANDARD', label: '45 à 90 jours', count: standardCount },
    ]);
    return () => {
      setFilterOptions([]);
    };
  }, [apiAccounts, setActiveFilter, setFilterCategoryLabel, setFilterOptions]);

  const filtered = useMemo(() => {
    let list = apiAccounts ?? [];
    if (activeFilter === 'URGENT') list = list.filter((a) => a.daysRemaining <= 45);
    if (activeFilter === 'STANDARD') list = list.filter((a) => a.daysRemaining > 45);

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      list = list.filter(
        (a) =>
          a.name.toLowerCase().includes(q) ||
          a.industry.toLowerCase().includes(q) ||
          a.activeService.toLowerCase().includes(q)
      );
    }
    return list;
  }, [apiAccounts, activeFilter, searchQuery]);

  return (
    <div className="flex-1 flex flex-col gap-6 p-6 md:p-8 overflow-y-auto select-none bg-[#ECEAE5] dark:bg-[#242124]">
      {loadError && <p role="alert" className="text-sm text-red-700">{loadError}</p>}
      {/* En-tête avec navigation de retour */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Link
            href="/kam/accounts"
            className="inline-flex items-center gap-1.5 text-xs text-zinc-500 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-white transition-colors mb-2"
          >
            <Icons.ArrowLeft size={13} />
            <span>Retour au Portefeuille</span>
          </Link>
          <h1 className="text-2xl font-black tracking-tight text-zinc-900 dark:text-white">
            Renouvellements à surveiller
          </h1>
          <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">
            {filtered.length} contrat{filtered.length > 1 ? 's' : ''} à échéance dépassée ou sous 90 jours
          </p>
        </div>
      </div>

      {/* Tableau détaillé et compact */}
      <div className="bg-[#F6F5F2] dark:bg-[#2D2A2D] rounded-xl p-6 border border-black/5 dark:border-white/5">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-black/5 dark:border-white/5 text-[11px] font-semibold text-zinc-400 dark:text-zinc-500">
                <th className="pb-3 font-semibold">Compte & Secteur</th>
                <th className="pb-3 font-semibold">Échéance</th>
                <th className="pb-3 font-semibold">Délai restant</th>
                <th className="pb-3 font-semibold">Services souscrits</th>
                <th className="pb-3 font-semibold">MRR sous contrat</th>
                <th className="pb-3 font-semibold">Avancement</th>
              </tr>
            </thead>
            <tbody>
              {apiAccounts !== null && !loadError && filtered.length === 0 && <tr><td colSpan={6} className="py-8 text-center text-sm text-zinc-500">Aucun renouvellement à surveiller.</td></tr>}
              {filtered.map((acc) => (
                <tr
                  key={acc.id}
                  onClick={() => router.push(`/kam/briefing?id=${encodeURIComponent(acc.accountId)}`)}
                  className="border-b border-black/5 dark:border-white/5 last:border-0 hover:bg-black/[0.03] dark:hover:bg-white/[0.03] transition-colors cursor-pointer"
                >
                  <td className="py-3.5 pr-4">
                    <span className="block text-xs font-semibold text-zinc-900 dark:text-white">
                      {acc.name}
                    </span>
                    <span className="block text-[11px] text-zinc-400 dark:text-zinc-500">
                      {acc.industry}
                    </span>
                  </td>
                  <td className="py-3.5 text-xs text-zinc-800 dark:text-zinc-200 font-medium pr-4">
                    {acc.renewalDate}
                  </td>
                  <td className="py-3.5 pr-4">
                    <span className="inline-block px-2 py-0.5 rounded text-[11px] font-medium border-0 bg-black/5 dark:bg-white/10 text-zinc-700 dark:text-zinc-300">
                      {renewalLabel(acc.daysRemaining)}
                    </span>
                  </td>
                  <td className="py-3.5 text-xs text-zinc-600 dark:text-zinc-400 pr-4">
                    {acc.activeService}
                  </td>
                  <td className="py-3.5 text-xs text-zinc-900 dark:text-white font-mono font-semibold pr-4">
                    {acc.monthlyRevenue}
                  </td>
                  <td className="py-3.5 text-xs text-zinc-500 dark:text-zinc-400">
                    {acc.status}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
