"use client";

import React from 'react';
import { StrategicVisit } from './kamTypes';
import { Icons } from '@/components/shared/Icons';

interface KamAccountPlanModalProps {
  visit: StrategicVisit | null;
  isOpen: boolean;
  onClose: () => void;
}

export default function KamAccountPlanModal({
  visit,
  isOpen,
  onClose
}: KamAccountPlanModalProps) {
  if (!isOpen || !visit) return null;

  const briefing = visit.briefing;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 md:p-6 bg-black/70 backdrop-blur-md animate-fade-in overflow-y-auto">
      <div className="relative w-full max-w-6xl max-h-[90vh] flex flex-col bg-white dark:bg-[#121215] rounded-3xl border border-black/10 dark:border-white/10 shadow-2xl overflow-hidden">
        
        {/* Header */}
        <div className="flex items-center justify-between p-5 bg-zinc-50 dark:bg-[#1C1C1E] border-b border-black/5 dark:border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-blue-600 text-white flex items-center justify-center shadow-md">
              <Icons.LineChart size={20} />
            </div>
            <div>
              <h2 className="text-lg font-extrabold text-zinc-900 dark:text-white">
                Plan de Compte Stratégique 2026–2027 — {visit.account_name}
              </h2>
              <p className="text-xs text-zinc-500 dark:text-zinc-400">
                Share of Wallet (Part de portefeuille), Déplacement concurrentiel & Roadmap de conquête.
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-2 text-zinc-400 hover:text-black dark:hover:text-white hover:bg-zinc-200 dark:hover:bg-zinc-800 rounded-full transition-colors"
          >
            <Icons.Close size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 p-6 space-y-6 overflow-y-auto">
          
          <section className="space-y-3 rounded-[26px] bg-zinc-50 p-5 dark:bg-[#2F2C30]">
            <h3 className="text-[21px] font-semibold">Données financières</h3>
            <p className="text-[14px] leading-[22px] text-zinc-500">Les revenus et la part de portefeuille restent à documenter à partir des contrats.</p>
          </section>

          {/* Bottom Grid : Opportunités Stratégiques Orange */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {briefing.ai_hypotheses_and_playbook.orange_opportunities.map((opp, idx) => (
              <div key={idx} className="p-4 bg-zinc-50 dark:bg-[#1C1C1E] rounded-2xl border border-black/5 dark:border-white/10 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-extrabold text-blue-600 dark:text-blue-400 uppercase">
                      Opportunité #{idx + 1}
                    </span>
                    <span className="px-2 py-0.5 bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 rounded-full text-xs font-extrabold">
                      {opp.potential_mrr == null ? 'À chiffrer' : `${opp.potential_mrr.toLocaleString()} / mois`}
                    </span>
                  </div>

                  <h4 className="text-sm font-extrabold text-zinc-900 dark:text-white mt-1">
                    {opp.solution_category}
                  </h4>

                  <p className="text-xs text-zinc-600 dark:text-zinc-300 mt-2 leading-relaxed">
                    {opp.value_proposition}
                  </p>
                </div>

                <div className="mt-4 pt-3 border-t border-black/5 dark:border-white/5 flex items-center justify-between text-xs">
                  <span className="text-zinc-400">Statut : En qualification</span>
                  <button className="px-3 py-1 bg-black text-white dark:bg-white dark:text-black rounded-lg font-semibold text-[11px] hover:opacity-90 transition-opacity">
                    Intégrer au Devis
                  </button>
                </div>
              </div>
            ))}
          </div>

        </div>

      </div>
    </div>
  );
}
