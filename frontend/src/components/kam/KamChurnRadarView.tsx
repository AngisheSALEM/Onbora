"use client";

import React, { useState, useEffect } from 'react';
import { Icons } from '@/components/shared/Icons';
import { fetchAPI } from '@/lib/api';
import Pagination from './Pagination';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';

interface ChurnAlert {
  id: string;
  enterprise_id: number;
  enterprise_name: string;
  sector: string;
  churn_risk_level: 'CRITICAL' | 'HIGH' | 'MEDIUM';
  churn_score: number | null;
  basis?: 'declared' | 'validated';
  at_stake_monthly_revenue_usd: number | null;
  signals_detected: string[];
  retention_action_plan: {
    urgency: string;
    action: string;
    recommended_talk_track: string;
  };
}

interface UpsellOpportunity {
  id: string;
  enterprise_id: number;
  enterprise_name: string;
  sector: string;
  target_solution: string;
  confidence_score: number | null;
  potential_additional_mrr_usd: number | null;
  trigger_event: string;
  value_proposition: string;
}

interface RadarData {
  critical_churn_count: number;
  high_churn_count: number;
  medium_churn_count?: number;
  churn_alerts: ChurnAlert[];
  total_upsell_potential_mrr: number | null;
  upsell_opportunities: UpsellOpportunity[];
}

export default function KamChurnRadarView() {
  const [radarData, setRadarData] = useState<RadarData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'CHURN' | 'UPSELL'>('CHURN');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // Pagination states
  const [churnPage, setChurnPage] = useState(1);
  const [upsellPage, setUpsellPage] = useState(1);
  const PAGE_SIZE = 5;

  useEffect(() => {
    const controller = new AbortController();
    fetchAPI('/api/kam/churn-radar/', { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setRadarData(data); })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) setError(err instanceof Error ? err.message : 'Chargement indisponible. Réessayez.');
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, []);

  const fetchRadar = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAPI('/api/kam/churn-radar/');
      setRadarData(data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Erreur de chargement du radar.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const copyRetentionPlan = (alert: ChurnAlert) => {
    const text = `PLAN D'ACTION : ${alert.enterprise_name}
Délai : ${alert.retention_action_plan.urgency === 'IMMEDIATE_48H' ? '48 heures' : '7 jours'}
Chiffre en jeu : ${alert.at_stake_monthly_revenue_usd == null ? 'Non renseigné' : `${alert.at_stake_monthly_revenue_usd} USD/mois`}

Signaux détectés :
${alert.signals_detected.map(s => `- ${s}`).join('\n')}

Action recommandée :
${alert.retention_action_plan.action}
`;
    navigator.clipboard.writeText(text);
    setCopiedId(alert.id);
    setTimeout(() => setCopiedId(null), 2500);
  };

  const totalChurnItems = radarData?.churn_alerts.length || 0;
  const totalChurnPages = Math.max(1, Math.ceil(totalChurnItems / PAGE_SIZE));
  const paginatedChurnAlerts = (radarData?.churn_alerts || []).slice(
    (churnPage - 1) * PAGE_SIZE,
    churnPage * PAGE_SIZE
  );

  const totalUpsellItems = radarData?.upsell_opportunities.length || 0;
  const totalUpsellPages = Math.max(1, Math.ceil(totalUpsellItems / PAGE_SIZE));
  const paginatedUpsellOpportunities = (radarData?.upsell_opportunities || []).slice(
    (upsellPage - 1) * PAGE_SIZE,
    upsellPage * PAGE_SIZE
  );

  return (
    <div className="flex-1 flex flex-col h-full bg-[#ECEAE5] dark:bg-[#242124] overflow-y-auto p-6 md:p-8 select-none transition-colors duration-300">
      
      {/* 1. TOP HEADER & METRICS */}
      <div className="mb-6 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-zinc-500/10 text-[#787570]">
                <Icons.AlertTriangle size={12} />
                Radar Proactif
              </span>
              <span className="text-[11px] text-[#6E6C67] dark:text-[#A1A1AA]">
                Détection préventive Taux d&apos;abandon & Opportunités de Vente additionnelle
              </span>
            </div>
            <h2 className="text-xl font-bold text-zinc-900 dark:text-white tracking-tight">
              Surveillance Portefeuille & Alertes Stratégiques
            </h2>
          </div>

          <button
            onClick={fetchRadar}
            disabled={loading}
            className="p-2.5 bg-[#FFFFFF] dark:bg-[#2F2C30] hover:bg-[#ECEAE5] dark:hover:bg-[#3B373D] text-zinc-700 dark:text-zinc-200 rounded-2xl transition-colors cursor-pointer self-start md:self-auto"
          >
            <Icons.RefreshCw size={16} className={loading ? "opacity-40" : ""} />
          </button>
        </div>

        {/* 2 Tabs: Taux d'abandon vs Vente additionnelle */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => setActiveTab('CHURN')}
            className={`flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-bold transition-all cursor-pointer ${
              activeTab === 'CHURN'
                ? 'bg-[#55524E] text-white shadow-none'
                : 'bg-[#FFFFFF] dark:bg-[#2F2C30] text-zinc-700 dark:text-zinc-300 hover:bg-[#ECEAE5] dark:hover:bg-[#3B373D]'
            }`}
          >
            <Icons.AlertTriangle size={15} />
            <span>Risques d&apos;abandon ({radarData?.churn_alerts.length || 0})</span>
            {radarData && radarData.critical_churn_count > 0 && (
              <span className="px-1.5 py-0.2 rounded-full bg-zinc-600 text-white text-[10px]">
                {radarData.critical_churn_count} critiques
              </span>
            )}
          </button>

          <button
            onClick={() => setActiveTab('UPSELL')}
            className={`flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-bold transition-all cursor-pointer ${
              activeTab === 'UPSELL'
                ? 'bg-[#55524E] text-white shadow-none'
                : 'bg-[#FFFFFF] dark:bg-[#2F2C30] text-zinc-700 dark:text-zinc-300 hover:bg-[#ECEAE5] dark:hover:bg-[#3B373D]'
            }`}
          >
            <Icons.TrendingUp size={15} />
            <span>Opportunités de Vente additionnelle ({radarData?.upsell_opportunities.length || 0})</span>
            {radarData && (
              <span className="px-2 py-0.5 rounded-full bg-zinc-500/10 text-zinc-600 dark:text-zinc-300 text-[10px] font-extrabold">
                {radarData.total_upsell_potential_mrr == null ? 'Non renseigné' : `${radarData.total_upsell_potential_mrr.toLocaleString('fr-FR')} $/mois`}
              </span>
            )}
          </button>
        </div>
      </div>

      {/* 2. MAIN CONTENT AREA */}
      {loading ? (
        <div aria-busy="true" className="space-y-4"><SkeletonBox height={220} /><SkeletonBox height={220} /></div>
      ) : error ? (
        <div className="p-8 rounded-3xl bg-[#FFFFFF] dark:bg-[#2F2C30] text-center max-w-md mx-auto my-auto space-y-3">
          <Icons.AlertTriangle size={32} className="text-zinc-600 dark:text-zinc-300 mx-auto" />
          <h4 className="text-sm font-bold text-zinc-900 dark:text-white">Erreur radar</h4>
          <p className="text-xs text-zinc-500">{error}</p>
        </div>
      ) : activeTab === 'CHURN' ? (
        /* TAUX D'ABANDON ALERTS LIST */
        <div className="space-y-4">
          {totalChurnItems === 0 ? (
            <div className="p-12 text-center bg-[#FFFFFF] dark:bg-[#2F2C30] rounded-3xl space-y-2">
              <Icons.CheckCircle size={32} className="text-zinc-600 dark:text-zinc-300 mx-auto" />
              <h4 className="text-sm font-bold text-zinc-900 dark:text-white">Aucun signal à traiter</h4>
              <p className="text-xs text-zinc-500">Aucun incident, difficulté ou échéance proche dans les données renseignées.</p>
            </div>
          ) : (
            <>
              {paginatedChurnAlerts.map((alert) => (
                <div
                  key={alert.id}
                  className="p-6 rounded-[28px] bg-[#FFFFFF] dark:bg-[#2F2C30] shadow-none space-y-4"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-black/5 dark:border-white/5">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-2xl bg-zinc-500/10 text-zinc-600 dark:text-zinc-300 flex items-center justify-center shrink-0">
                        <Icons.AlertTriangle size={20} />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-sm font-extrabold text-zinc-900 dark:text-white">
                            {alert.enterprise_name}
                          </h3>
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-zinc-500/10 text-zinc-600 dark:text-zinc-300 uppercase tracking-wider">
                            {alert.churn_risk_level === 'CRITICAL' ? 'Risque critique' : alert.churn_risk_level === 'HIGH' ? 'Risque élevé' : 'À surveiller'}
                          </span>
                        </div>
                        <span className="text-[11px] text-[#6E6C67] dark:text-[#A1A1AA]">
                          Secteur : {alert.sector || 'Non renseigné'} • {alert.basis === 'validated' ? 'Signaux validés' : 'Signaux déclarés'} • En jeu : <strong className="text-zinc-900 dark:text-white">{alert.at_stake_monthly_revenue_usd == null ? 'Non renseigné' : `${alert.at_stake_monthly_revenue_usd} $/mois`}</strong>
                        </span>
                      </div>
                    </div>

                    <button
                      onClick={() => copyRetentionPlan(alert)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#ECEAE5] dark:bg-[#3B373D] hover:bg-[#E4E1DB] dark:hover:bg-[#48434B] text-zinc-800 dark:text-zinc-200 text-xs font-semibold rounded-xl transition-all cursor-pointer self-start md:self-auto"
                    >
                      {copiedId === alert.id ? <Icons.Check size={13} /> : <Icons.Copy size={13} />}
                      <span>{copiedId === alert.id ? "Plan copié !" : "Copier plan d'action"}</span>
                    </button>
                  </div>

                  {/* Signals List */}
                  <div className="space-y-1.5">
                    <span className="text-[10px] font-bold text-[#6E6C67] dark:text-[#A1A1AA] uppercase tracking-wider">
                      Signaux relevés
                    </span>
                    <div className="space-y-1">
                      {alert.signals_detected.map((sig, idx) => (
                        <div
                          key={idx}
                          className="flex items-center gap-2 text-xs text-zinc-700 dark:text-zinc-300"
                        >
                          <span className="w-1.5 h-1.5 rounded-full bg-zinc-600 shrink-0" />
                          <span>{sig}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Retention Plan */}
                  <div className="p-4 rounded-2xl bg-[#ECEAE5] dark:bg-[#3B373D] space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-extrabold text-zinc-900 dark:text-white uppercase tracking-wide">
                        {alert.retention_action_plan.urgency === 'IMMEDIATE_48H' ? 'À traiter sous 48 h' : 'À planifier sous 7 jours'}
                      </span>
                    </div>
                    <p className="text-xs text-zinc-700 dark:text-zinc-300">
                      <strong>Action recommandée :</strong> {alert.retention_action_plan.action}
                    </p>
                    {alert.retention_action_plan.recommended_talk_track && <p className="text-[11px] text-zinc-600 dark:text-zinc-400">
                      Argument : {alert.retention_action_plan.recommended_talk_track}
                    </p>}
                  </div>
                </div>
              ))}

              <Pagination
                currentPage={churnPage}
                totalPages={totalChurnPages}
                totalItems={totalChurnItems}
                pageSize={PAGE_SIZE}
                itemName="comptes à risque"
                onPageChange={setChurnPage}
              />
            </>
          )}
        </div>
      ) : (
        /* VENTE ADDITIONNELLE OPPORTUNITIES LIST */
        <div className="space-y-4">
          {totalUpsellItems === 0 ? (
            <div className="p-12 text-center bg-[#FFFFFF] dark:bg-[#2F2C30] rounded-3xl space-y-2">
              <Icons.TrendingUp size={32} className="text-[#787570] mx-auto" />
              <h4 className="text-sm font-bold text-zinc-900 dark:text-white">Aucune opportunité disponible</h4>
              <p className="text-xs text-zinc-500">Les offres apparaissent ici dès que leurs règles d’éligibilité et le besoin du client sont validés.</p>
            </div>
          ) : (
            <>
              {paginatedUpsellOpportunities.map((opp) => (
                <div
                  key={opp.id}
                  className="p-6 rounded-[28px] bg-[#FFFFFF] dark:bg-[#2F2C30] shadow-none flex flex-col md:flex-row md:items-center justify-between gap-5"
                >
                  <div className="space-y-2 flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h3 className="text-sm font-extrabold text-zinc-900 dark:text-white">
                        {opp.enterprise_name}
                      </h3>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-zinc-500/10 text-[#787570]">
                        {opp.sector}
                      </span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-zinc-500/10 text-zinc-600 dark:text-zinc-300">
                        {opp.confidence_score == null ? 'À qualifier' : `Indice ${opp.confidence_score}`}
                      </span>
                    </div>

                    <div className="text-xs text-zinc-700 dark:text-zinc-300">
                      <strong className="text-zinc-900 dark:text-white">Solution d&apos;expansion recommandée : </strong>
                      <span className="text-[#787570] font-bold">{opp.target_solution}</span>
                    </div>

                    <p className="text-xs text-[#6E6C67] dark:text-[#A1A1AA]">
                      <strong>Événement déclencheur :</strong> {opp.trigger_event}
                    </p>

                    <p className="text-xs text-zinc-600 dark:text-zinc-300 italic">
                      &ldquo;{opp.value_proposition}&rdquo;
                    </p>
                  </div>

                  <div className="text-right shrink-0 pt-3 md:pt-0 border-t md:border-t-0 border-black/5 dark:border-white/5">
                    <span className="text-[10px] font-bold text-[#6E6C67] dark:text-[#A1A1AA] uppercase tracking-wider block">
                      Gain MRR Estimé
                    </span>
                    <span className="text-base font-extrabold text-zinc-600 dark:text-zinc-300">
                      {opp.potential_additional_mrr_usd == null ? 'À chiffrer' : `${opp.potential_additional_mrr_usd.toLocaleString('fr-FR')} $/mois`}
                    </span>
                  </div>
                </div>
              ))}

              <Pagination
                currentPage={upsellPage}
                totalPages={totalUpsellPages}
                totalItems={totalUpsellItems}
                pageSize={PAGE_SIZE}
                itemName="opportunités"
                onPageChange={setUpsellPage}
              />
            </>
          )}
        </div>
      )}

    </div>
  );
}
