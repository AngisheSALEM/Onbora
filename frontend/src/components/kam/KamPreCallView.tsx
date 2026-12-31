"use client";

import React, { useState, useEffect, useRef } from 'react';
import { CompanyResearchStatus, companyResearchNotice, waitForCompanyResearch } from '@/lib/companyResearch';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { Icons } from '@/components/shared/Icons';
import { StrategicVisit } from './kamTypes';
import { fetchAPI, downloadBlobAPI } from '@/lib/api';
import { KamTechnicalSheetModal, TechnicalSpecsData } from './KamTechnicalSheetModal';
import KamAccountComparisonSection from './KamAccountComparisonSection';
import KamAccountNewsTab from './KamAccountNewsTab';
import KamCrmHistory from './KamCrmHistory';
import KamAccountHistoryTab from './KamAccountHistoryTab';
import type { CanonicalAccount } from './CanonicalBundleView';
import CoreAccountDetails from './CoreAccountDetails';

// ============================================================================
// DATA TYPES
// ============================================================================

export interface SourceRef {
  evidence_id: number | string;
  title?: string;
  url: string;
  publisher?: string;
}

export interface SourcedStatement {
  text: string;
  sources?: SourceRef[];
}

export interface RecommendedSolutionItem {
  id?: string;
  name: string;
  category: string;
  description: string;
  sla?: string;
  rdc_availability?: string;
}

export interface EvidenceItem {
  evidence_id: number | string;
  url: string;
  title: string;
  publisher: string;
  source_type: string;
  relationship: string;
  access_status: string;
  relevance_score: number;
  verdict: string;
  reasons: string[];
  relevant_excerpt: string;
  collected_at: string;
}

export interface DiscoveredSource {
  url: string;
  title: string;
  snippet?: string;
  category: string;
  query: string;
  provider: string;
  discovery_score: number;
}

export interface OnboraAnalysisBrief {
  canonical?: CanonicalAccount;
  human_notes?: { ai_summary?: OnboraAnalysisBrief['ai_summary']; recommended_solutions?: RecommendedSolutionItem[] };
  research_job?: CompanyResearchStatus | null;
  id?: number;
  enterprise_id: number | string;
  enterprise_name: string;
  enterprise_sector?: string;
  identity_status?: string;
  coverage?: string;
  company?: {
    legal_name?: string;
    trade_name?: string;
    rccm?: string;
    dossier_number?: string;
    province?: string;
    activity_arsp?: string;
  };
  ai_summary?: {
    status?: string;
    model?: string;
    overview: SourcedStatement;
    key_facts?: SourcedStatement[];
    contradictions?: SourcedStatement[];
    gaps?: string[];
  };
  recommended_solutions?: RecommendedSolutionItem[];
  commercial_preparation?: {
    questions: string[];
    solution_options: RecommendedSolutionItem[];
  };
  lead_qualification?: {
    status?: string;
    catalog_version?: string;
    journeys?: Array<{
      journey_id?: string;
      title: string;
      description?: string;
      verdict?: string;
      reason?: string;
      offers?: Array<{
        service_id?: string;
        name: string;
        category: string;
        description: string;
        rdc_availability?: string;
        sla?: string;
      }>;
    }>;
  };
  custom_pitch_angles?: Array<{
    target_solution?: string;
    angle_title?: string;
    business_impact?: string;
    recommended_package?: string;
  }>;
  real_needs?: NeedItem[];
  predicted_needs?: NeedItem[];
  evidence?: EvidenceItem[];
  sources?: DiscoveredSource[];
  installed_offers?: InstalledOfferItem[];
  created_at?: string;
  updated_at?: string;
}

export interface NeedItem {
  need: string;
  source?: string;
  visit_id?: number | string;
  status?: string;
  category?: string;
  reason?: string;
  priority?: string;
}

export interface InstalledOfferItem {
  id: number | string;
  is_demo?: boolean;
  sector_pillar_id?: string;
  installed_offer_name?: string;
  name?: string;
  category?: string;
  provider?: string;
  provider_label?: string;
  contract_status?: string;
  contract_status_label?: string;
  installation_date?: string | null;
  contract_end_date?: string | null;
  monthly_cost_mrr?: number;
  bandwidth_mbps?: number | null;
  active_licenses_count?: number;
  unresolved_tickets_count?: number;
  technical_equipment?: string;
  created_at?: string;
}

// Curated catalog presets for instant auto-completion
const ORANGE_CATALOG_PRESETS = [
  {
    name: "Fibre Dédiée Pro 100 Mbps",
    category: "Connectivité",
    description: "Liaison symétrique sécurisée à débit garanti 100% avec supervision proactive 24/7.",
    sla: "SLA 99.99% · GTR 4h"
  },
  {
    name: "SD-WAN Managé Multi-Sites",
    category: "Réseaux",
    description: "Interconnexion résiliente de succursales avec routage intelligent et tunnels IPsec chiffrés.",
    sla: "Supervision 24/7"
  },
  {
    name: "CyberSOC 24/7 & Firewall Managé",
    category: "Cybersécurité",
    description: "Protection périmétrique, filtrage DNS et détection d'intrusions opérée par Orange Cyberdefense.",
    sla: "Temps d'alerte < 15 min"
  },
  {
    name: "Orange Money B2B & API Bulk Payments",
    category: "Monétique",
    description: "Paiement de salaires en masse et encaissement sécurisé par API directe pour les grandes entreprises.",
    sla: "Disponibilité 99.9%"
  },
  {
    name: "Cloud Backup Datacenter Kinshasa",
    category: "Cloud & Hébergement",
    description: "Sauvegarde automatisée et hébergement souverain en Datacenter Tier III avec réplication.",
    sla: "RPO 1h · RTO 2h"
  },
  {
    name: "Flotte Mobile Entreprise (Business GFU)",
    category: "Mobile & Flotte",
    description: "Partage d'un pool d'heures d'appels intra-flotte illimités et forfaits data mutualisés.",
    sla: "Gestionnaire dédié"
  },
  {
    name: "Offre Mobile Postpayé (Business Flex)",
    category: "Mobile & Flotte",
    description: "Facturation centralisée des lignes mobiles professionnelles avec plafonnement et suivi consommation.",
    sla: "Facture mensuelle unique"
  },
  {
    name: "IP-VPN MPLS National",
    category: "Réseaux",
    description: "Réseau privé d'entreprise reliant Kinshasa, Lubumbashi, Kolwezi et Goma avec QOS garantie.",
    sla: "SLA 99.9% · GTR 4h"
  },
  {
    name: "Liaison Satellite VSAT Backup",
    category: "Connectivité",
    description: "Connectivité de secours pour sites miniers ou zones reculées hors emprise fibre optique.",
    sla: "GTR 8h"
  },
  {
    name: "VoIP Trunk SIP & Standard Téléphonique",
    category: "Téléphonie",
    description: "Acheminement VoIP haute qualité avec numéros courts et accueil vocal interactif (IVR).",
    sla: "Qualité HD Voice"
  }
];

interface KamPreCallViewProps {
  assignedAccounts: StrategicVisit[];
  initialAccountId?: string | number;
  initialTab?: string;
  initialPeerId?: number;
  onLaunchMeetingForAccount?: (accountId: number | string) => void;
  onBackToAccounts?: () => void;
}

function BriefingFactText({ text }: { text: string }) {
  const fact = text.match(/^(\p{L}[^:\n]*?:[ \t]*)(?!\/\/)(\S[\s\S]*)$/u);
  if (!fact) return text;

  return <>{fact[1]}<strong className="font-bold">{fact[2]}</strong></>;
}

function MeetingPreparation({ questions }: { questions: string[] }) {
  const [copyStatus, setCopyStatus] = useState('');

  async function copyQuestions() {
    try {
      await navigator.clipboard.writeText(questions.map((question, index) => `${index + 1}. ${question}`).join('\n'));
      setCopyStatus('Questions copiées.');
    } catch {
      setCopyStatus('Copie automatique indisponible. Vous pouvez sélectionner les questions et les copier.');
    }
  }

  return (
    <details className="group mt-6 rounded-xl bg-[var(--surface-primary)]">
      <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 rounded-xl px-4 py-3 text-golden-body-sm font-semibold focus-visible:outline-2 focus-visible:outline-[var(--color-primary-blue)] [&::-webkit-details-marker]:hidden">
        <span>Questions à préparer pour le rendez-vous</span>
        <Icons.ChevronDown size={16} className="shrink-0 group-open:rotate-180" aria-hidden="true" />
      </summary>
      <div className="space-y-3 px-4 pb-4">
        <ol className="list-decimal space-y-2 pl-5 text-golden-body-sm text-zinc-700 select-text dark:text-zinc-300">
          {questions.map((question, index) => <li key={index}>{question}</li>)}
        </ol>
        <button
          type="button"
          onClick={copyQuestions}
          className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-lg bg-[var(--surface-secondary)] px-3 text-golden-body-sm font-medium hover:bg-[var(--surface-tertiary)] focus-visible:outline-2 focus-visible:outline-[var(--color-primary-blue)]"
        >
          <Icons.Copy size={16} aria-hidden="true" />
          Copier les questions
        </button>
        <p role="status" className="text-golden-subhead text-zinc-700 empty:sr-only dark:text-zinc-300">{copyStatus}</p>
      </div>
    </details>
  );
}

export default function KamPreCallView({
  assignedAccounts,
  initialAccountId,
  initialTab,
  initialPeerId,
  onLaunchMeetingForAccount,
  onBackToAccounts,
}: KamPreCallViewProps) {
  const [selectedAccountId, setSelectedAccountId] = useState<string>(
    initialAccountId ? String(initialAccountId) : (assignedAccounts[0]?.id || '')
  );
  const [briefingData, setBriefingData] = useState<OnboraAnalysisBrief | null>(null);
  const [loading, setLoading] = useState(false);
  const briefingRequest = useRef<AbortController | null>(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Sections of the account, including its commercial activity history.
  const [activeTab, setActiveTab] = useState<'brief' | 'details' | 'compare' | 'news' | 'history'>(
    initialTab === 'history' ? 'history' : initialTab === 'compare' ? 'compare' : initialTab === 'news' ? 'news' : 'brief'
  );
  const [accountNewsCount, setAccountNewsCount] = useState<number>(0);
  const [actionFormAccount, setActionFormAccount] = useState<string | null>(null);
  const showActionForm = actionFormAccount === selectedAccountId;
  const visibleTab = activeTab;

  // Manual Editing States
  const [isEditing, setIsEditing] = useState(false);
  const editingBrief = useRef(false);
  const [researchError, setResearchError] = useState('');
  useEffect(() => { editingBrief.current = isEditing; }, [isEditing]);
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Editable Form Buffers
  const [editOverview, setEditOverview] = useState('');
  const [editKeyFacts, setEditKeyFacts] = useState<string[]>([]);
  const [editContradictions, setEditContradictions] = useState<string[]>([]);
  const [editGaps, setEditGaps] = useState<string[]>([]);
  const [editSolutions, setEditSolutions] = useState<RecommendedSolutionItem[]>([]);

  // Sub-tabs for Solutions: 'recommended' | 'installed'
  const [solutionsTab, setSolutionsTab] = useState<'recommended' | 'installed'>('recommended');
  const [installedOffers, setInstalledOffers] = useState<InstalledOfferItem[]>([]);
  const [loadingInstalled, setLoadingInstalled] = useState(false);
  const installedRequest = useRef<AbortController | null>(null);
  const [showAddInstalledModal, setShowAddInstalledModal] = useState(false);

  // Form buffers for new installed product modal
  const [newInstalledName, setNewInstalledName] = useState('');
  const [sectorOptions, setSectorOptions] = useState<Array<{ id: string; name: string; category: string; description: string }>>([]);
  const [newInstalledPillar, setNewInstalledPillar] = useState('');
  const [installedError, setInstalledError] = useState('');
  const [newInstalledCategory, setNewInstalledCategory] = useState('Connectivité');
  const [newInstalledProvider, setNewInstalledProvider] = useState('ORANGE_BUSINESS');
  const [newInstalledStatus, setNewInstalledStatus] = useState('ACTIVE');
  const [newInstalledBandwidth, setNewInstalledBandwidth] = useState('');
  const [newInstalledLicenses, setNewInstalledLicenses] = useState('1');
  const [newInstalledMrr, setNewInstalledMrr] = useState('');
  const [newInstalledEndDate, setNewInstalledEndDate] = useState('');
  const [newInstalledEquipment, setNewInstalledEquipment] = useState('');
  const [isSubmittingInstalled, setIsSubmittingInstalled] = useState(false);

  // Temp inline add inputs
  const [newFactText, setNewFactText] = useState('');
  const [newGapText, setNewGapText] = useState('');
  const [newSolName, setNewSolName] = useState('');
  const [newSolCategory, setNewSolCategory] = useState('');
  const [newSolDesc, setNewSolDesc] = useState('');
  const [newSolSla, setNewSolSla] = useState('SLA 99.9%');

  // Autocomplete & Catalog Search States
  const [showCatalogSuggestions, setShowCatalogSuggestions] = useState(false);
  const [catalogSearchResults, setCatalogSearchResults] = useState<Record<string, string>[]>([]);
  const [isSearchingCatalog, setIsSearchingCatalog] = useState(false);
  const [showCatalogModal, setShowCatalogModal] = useState(false);
  const [catalogModalQuery, setCatalogModalQuery] = useState('');

  // Sources Accordion Drawer State
  const [showSourcesDrawer, setShowSourcesDrawer] = useState(false);

  // Technical Sheet (Fiche Technique) Modal & Specs States
  const [showTechnicalModal, setShowTechnicalModal] = useState(false);
  const [technicalSpecs, setTechnicalSpecs] = useState<TechnicalSpecsData | null>(null);
  const [loadingTechnicalSpecs, setLoadingTechnicalSpecs] = useState(false);
  const [regeneratingTechnicalSpecs, setRegeneratingTechnicalSpecs] = useState(false);

  const fetchTechnicalSpecs = async (forceRegenerate = false) => {
    if (!selectedAccountId) return;
    const cleanId = String(selectedAccountId).replace('account-', '');
    if (forceRegenerate) {
      setRegeneratingTechnicalSpecs(true);
    } else {
      setLoadingTechnicalSpecs(true);
    }
    try {
      const method = forceRegenerate ? 'POST' : 'GET';
      const body = forceRegenerate && editSolutions.length > 0 ? JSON.stringify({ solutions: editSolutions }) : undefined;
      const data: TechnicalSpecsData = await fetchAPI(`/api/kam/pre-call/${cleanId}/technical-specs/`, {
        method,
        headers: body ? { 'Content-Type': 'application/json' } : undefined,
        body
      });
      setTechnicalSpecs(data);
    } catch (err) {
      console.error('Erreur chargement fiche technique:', err);
    } finally {
      setLoadingTechnicalSpecs(false);
      setRegeneratingTechnicalSpecs(false);
    }
  };

  const handleOpenTechnicalModal = () => {
    setShowTechnicalModal(true);
    if (!technicalSpecs) {
      fetchTechnicalSpecs(false);
    }
  };

  const handleDownloadTechnicalPdf = async () => {
    if (!selectedAccountId) return;
    const cleanId = String(selectedAccountId).replace('account-', '');
    const companyName = briefingData?.enterprise_name || 'Entreprise';
    const safeName = companyName.replace(/[^a-zA-Z0-9_-]/g, '_');
    const ref = technicalSpecs?.reference || `FT-2026-${cleanId}`;
    try {
      await downloadBlobAPI(`/api/kam/pre-call/${cleanId}/technical-specs/pdf/`, `Fiche_Technique_${safeName}_${ref}.pdf`);
    } catch (err) {
      console.error('Erreur téléchargement PDF fiche technique:', err);
    }
  };

  // Extraire les solutions recommandées
  const extractRecommendedSolutions = (data: OnboraAnalysisBrief): RecommendedSolutionItem[] => {
    if (Array.isArray(data.recommended_solutions)) {
      return data.recommended_solutions.length > 0
        ? data.recommended_solutions
        : data.commercial_preparation?.solution_options || [];
    }
    const extracted: RecommendedSolutionItem[] = [];
    const seenNames = new Set<string>();

    if (data.lead_qualification?.journeys) {
      for (const journey of data.lead_qualification.journeys) {
        if (journey.offers) {
          for (const off of journey.offers) {
            if (!seenNames.has(off.name)) {
              seenNames.add(off.name);
              extracted.push({
                id: off.service_id || String(extracted.length + 1),
                name: off.name,
                category: off.category || 'Connectivité',
                description: off.description || journey.reason || 'Solution adaptée au profil identifié.',
                sla: off.sla || 'GTR 4h · SLA 99.9%',
                rdc_availability: off.rdc_availability || 'Validée RDC',
              });
            }
          }
        }
      }
    }

    if (extracted.length === 0 && data.custom_pitch_angles) {
      data.custom_pitch_angles.forEach((angle, idx) => {
        extracted.push({
          id: String(idx + 1),
          name: angle.recommended_package || angle.target_solution || 'Offre Sur-Mesure Orange',
          category: 'Orange Business',
          description: angle.business_impact || angle.angle_title || 'Solution stratégique recommandée.',
          sla: 'GTR 4h · SLA 99.9%',
          rdc_availability: 'Validée RDC',
        });
      });
    }

    return extracted;
  };

  const populateEditBuffers = (data: OnboraAnalysisBrief) => {
    const draft = data.human_notes?.ai_summary || data.ai_summary;
    setEditOverview(draft?.overview?.text || '');
    setEditKeyFacts((draft?.key_facts || []).map((f) => f.text));
    setEditContradictions((draft?.contradictions || []).map((c) => c.text));
    setEditGaps(draft?.gaps || []);
    setEditSolutions(data.human_notes?.recommended_solutions || data.recommended_solutions || []);
  };

  const fetchInstalledOffers = async (accountId: string) => {
    installedRequest.current?.abort();
    const controller = new AbortController();
    installedRequest.current = controller;
    const cleanId = String(accountId).replace('account-', '');
    setLoadingInstalled(true);
    setInstalledOffers([]);
    setSectorOptions([]);
    setInstalledError('');
    setNewInstalledPillar('');
    try {
      const [data, options] = await Promise.all([
        fetchAPI(`/api/kam/accounts/${cleanId}/installed-offers/`, { signal: controller.signal }),
        fetchAPI(`/api/kam/accounts/${cleanId}/installed-offers/?options=sector`, { signal: controller.signal }),
      ]);
      setSectorOptions(options);
      if (Array.isArray(data)) {
        setInstalledOffers(data);
      }
    } catch (e) {
      if (controller.signal.aborted) return;
      console.error('Erreur chargement solutions implantées:', e);
      setInstalledError('Parc indisponible. Rechargez la fiche pour réessayer.');
    } finally {
      if (!controller.signal.aborted) setLoadingInstalled(false);
    }
  };

  const handleAddInstalledOffer = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!newInstalledName.trim() || !selectedAccountId) return;
    setIsSubmittingInstalled(true);
    setInstalledError('');
    try {
      const cleanId = String(selectedAccountId).replace('account-', '');
      const created = await fetchAPI(`/api/kam/accounts/${cleanId}/installed-offers/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          installed_offer_name: newInstalledName.trim(),
          sector_pillar_id: newInstalledPillar,
          category: newInstalledCategory,
          provider: newInstalledProvider,
          contract_status: newInstalledStatus,
          bandwidth_mbps: newInstalledBandwidth ? parseInt(newInstalledBandwidth, 10) : null,
          active_licenses_count: newInstalledLicenses ? parseInt(newInstalledLicenses, 10) : 1,
          monthly_cost_mrr: newInstalledMrr ? parseFloat(newInstalledMrr) : 0,
          contract_end_date: newInstalledEndDate || null,
          technical_equipment: newInstalledEquipment.trim(),
        }),
      });
      setInstalledOffers((prev) => [created, ...prev]);
      setShowAddInstalledModal(false);
      setNewInstalledName('');
      setNewInstalledPillar('');
      setNewInstalledBandwidth('');
      setNewInstalledMrr('');
      setNewInstalledEndDate('');
      setNewInstalledEquipment('');
    } catch (err) {
      console.error('Erreur création solution implantée:', err);
      setInstalledError('Ajout impossible. Vérifiez les champs et réessayez.');
    } finally {
      setIsSubmittingInstalled(false);
    }
  };

  const handleDeleteInstalledOffer = async (offerId: string | number) => {
    if (!selectedAccountId) return;
    const cleanId = String(selectedAccountId).replace('account-', '');
    try {
      await fetchAPI(`/api/kam/accounts/${cleanId}/installed-offers/${offerId}/`, {
        method: 'DELETE',
      });
      setInstalledOffers((prev) => prev.filter((o) => o.id !== offerId));
    } catch (err) {
      console.error('Erreur suppression solution implantée:', err);
      setInstalledError('Suppression impossible. Réessayez.');
    }
  };

  const fetchBriefing = async (accountId: string, forceRegenerate = false) => {
    briefingRequest.current?.abort();
    const controller = new AbortController();
    briefingRequest.current = controller;
    setLoading(true);
    setError(null);
    setIsEditing(false);
    setResearchError('');
    try {
      const cleanId = String(accountId).replace('account-', '');
      const method = forceRegenerate ? 'POST' : 'GET';
      const data: OnboraAnalysisBrief = await fetchAPI(`/api/kam/pre-call/${cleanId}/`, {
        method, signal: controller.signal,
        headers: forceRegenerate ? { 'Idempotency-Key': crypto.randomUUID() } : undefined,
      });
      if (controller.signal.aborted) return;
      setBriefingData(data);
      populateEditBuffers(data);
      // Keep the saved brief visible while research runs; failures preserve it.
      if (data.research_job && ['queued', 'running'].includes(data.research_job.state)) {
        void waitForCompanyResearch(data.research_job, controller.signal)
          .then(async (job) => {
            if (controller.signal.aborted) return;
            if (job.state !== 'completed') {
              setBriefingData((current) => current ? { ...current, research_job: job } : current);
              return;
            }
            const refreshed: OnboraAnalysisBrief = await fetchAPI(`/api/kam/pre-call/${cleanId}/`, { signal: controller.signal });
            if (!controller.signal.aborted && !editingBrief.current) {
              setBriefingData(refreshed);
              populateEditBuffers(refreshed);
            }
          })
          .catch(() => {
            if (!controller.signal.aborted) setResearchError('L’actualisation n’a pas abouti. La fiche enregistrée reste disponible.');
          });
      }

    } catch (err: unknown) {
      if (controller.signal.aborted) return;
      const message = err instanceof Error ? err.message : "Erreur de chargement du brief.";
      setError(message);
    } finally {
      if (briefingRequest.current === controller && !controller.signal.aborted) setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled && initialAccountId) setSelectedAccountId(String(initialAccountId));
    });
    return () => { cancelled = true; };
  }, [initialAccountId]);

  useEffect(() => {
    if (!selectedAccountId) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (cancelled) return;
      setTechnicalSpecs(null);
      void fetchBriefing(selectedAccountId);
      void fetchInstalledOffers(selectedAccountId);
    });
    return () => {
      cancelled = true;
      briefingRequest.current?.abort();
      installedRequest.current?.abort();
    };
    // These requests belong to the selected account, not to editor state changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedAccountId]);

  const handleSaveBrief = async (forceResynthesize = true) => {
    if (!briefingData || !selectedAccountId) return;
    setIsSaving(true);
    setSaveError(null);
    try {
      const cleanId = String(selectedAccountId).replace('account-', '');
      const updatedAiSummary = {
        ...(briefingData.ai_summary || {}),
        status: 'kam_edited',
        overview: {
          text: editOverview,
          sources: briefingData.ai_summary?.overview?.sources || [],
        },
        key_facts: editKeyFacts.map((text, idx) => ({
          text,
          sources: briefingData.ai_summary?.key_facts?.[idx]?.sources || [],
        })),
        contradictions: editContradictions.map((text, idx) => ({
          text,
          sources: briefingData.ai_summary?.contradictions?.[idx]?.sources || [],
        })),
        gaps: editGaps,
      };

      const updatedData: OnboraAnalysisBrief = await fetchAPI(`/api/kam/pre-call/${cleanId}/`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ai_summary: updatedAiSummary,
          recommended_solutions: editSolutions,
          resynthesize: forceResynthesize,
        }),
      });

      setBriefingData(updatedData);
      populateEditBuffers(updatedData);
      setIsEditing(false);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Erreur lors de la mise à jour.";
      setSaveError(message);
    } finally {
      setIsSaving(false);
    }
  };

  // Catalog Auto-completion filtering
  const matchingSuggestions = newSolName.trim().length >= 1
    ? ORANGE_CATALOG_PRESETS.filter((p) =>
        p.name.toLowerCase().includes(newSolName.toLowerCase()) ||
        p.category.toLowerCase().includes(newSolName.toLowerCase())
      )
    : [];

  const selectCatalogOffer = (offer: { name: string; category?: string; description?: string; sla?: string }) => {
    setNewSolName(offer.name);
    if (offer.category) setNewSolCategory(offer.category);
    if (offer.description) setNewSolDesc(offer.description);
    if (offer.sla) setNewSolSla(offer.sla);
    setShowCatalogSuggestions(false);
    setShowCatalogModal(false);
  };

  // Search catalog through RAG API
  const handleSearchCatalog = async (queryText?: string) => {
    const q = (queryText !== undefined ? queryText : (catalogModalQuery || newSolName || 'Fibre')).trim();
    setCatalogModalQuery(q);
    setIsSearchingCatalog(true);
    setShowCatalogModal(true);
    try {
      const res = await fetchAPI('/api/ai/catalog/search/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q || 'Fibre', limit: 8 }),
      });
      if (res && Array.isArray(res.results) && res.results.length > 0) {
        setCatalogSearchResults(res.results);
      } else {
        // Fallback on local presets
        const lower = q.toLowerCase();
        setCatalogSearchResults(
          ORANGE_CATALOG_PRESETS.filter(
            (p) => p.name.toLowerCase().includes(lower) || p.category.toLowerCase().includes(lower)
          )
        );
      }
    } catch (e) {
      console.warn("Recherche catalogue locale :", e);
      const lower = q.toLowerCase();
      setCatalogSearchResults(
        ORANGE_CATALOG_PRESETS.filter(
          (p) => p.name.toLowerCase().includes(lower) || p.category.toLowerCase().includes(lower)
        )
      );
    } finally {
      setIsSearchingCatalog(false);
    }
  };

  const copyBriefingToClipboard = () => {
    if (!briefingData) return;
    const ai = briefingData.ai_summary;
    const solutions = extractRecommendedSolutions(briefingData);
    const text = `${briefingData.enterprise_name}

${ai?.overview?.text || ''}

Solutions recommandées :
${solutions.map((s, i) => `${i + 1}. [${s.category}] ${s.name} : ${s.description} (${s.sla || 'GTR 4h'})`).join('\n')}

Faits clés :
${(ai?.key_facts || []).map((f) => `- ${f.text}`).join('\n')}

Contradictions & Vigilance :
${(ai?.contradictions || []).map((c) => `- ${c.text}`).join('\n')}

Informations manquantes :
${(ai?.gaps || []).map((g) => `- ${g}`).join('\n')}
`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const currentAccount = assignedAccounts.find(
    (a) => String(a.id) === selectedAccountId || String(a.account_id) === selectedAccountId
  );

  const displayedSolutions = briefingData ? extractRecommendedSolutions(briefingData) : [];
  const enterpriseTitle = briefingData?.enterprise_name || currentAccount?.account_name || "Entreprise";
  const summaryOverview = briefingData?.ai_summary?.overview?.text?.trim() || '';
  // The Core AI dossier already lists these items: only the ones it does not contain are shown below it.
  const dossierTexts = new Set([...(briefingData?.canonical?.claims ?? []).map(claim => claim.text),
    ...(briefingData?.canonical?.limitations ?? []).map(item => item.label ?? '')]);
  const extraFacts = (briefingData?.ai_summary?.key_facts ?? []).filter(fact => !dossierTexts.has(fact.text));
  const extraGaps = (briefingData?.ai_summary?.gaps ?? []).filter(gap => !dossierTexts.has(gap));
  const summaryFacts = (briefingData?.ai_summary?.key_facts ?? []).slice(0, 5).map((fact) => fact.text);
  // Generated summaries concatenate the first five recorded facts. Preserve custom summaries as written.
  const overviewMatchesFacts = summaryFacts.length > 0 && summaryOverview === summaryFacts.map((fact) => `${fact.replace(/\.+$/, '')}.`).join(' ');
  const meetingQuestions = (briefingData?.commercial_preparation?.questions ?? []).map((question) => question.trim()).filter(Boolean);

  return (
    <div className="flex-1 min-w-0 flex flex-col h-full bg-[#ECEAE5] dark:bg-[#242124] overflow-y-auto p-4 sm:p-6 md:p-10 select-none transition-colors duration-300">
      
      {/* 1. TOP HEADER: ONLY COMPANY NAME & CLEAN ACTIONS */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div className="flex items-center gap-3 min-w-0">
          {onBackToAccounts && (
            <button
              onClick={onBackToAccounts}
              className="p-2 rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-zinc-600 dark:text-zinc-400 transition-colors cursor-pointer"
              title="Retour aux comptes"
            >
              <Icons.ChevronLeft size={18} />
            </button>
          )}

          <div className="min-w-0">
            <h1 className="text-2xl md:text-3xl font-extrabold text-zinc-900 dark:text-white tracking-tight break-words">
              {enterpriseTitle}
            </h1>
            {briefingData?.company?.province && (
              <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">
                {briefingData.company.province} {briefingData.company.activity_arsp ? `· ${briefingData.company.activity_arsp}` : ''}
              </p>
            )}
          </div>
        </div>

        {/* Clean, discreet top actions */}
        <div className="flex items-center flex-wrap gap-2">
          {visibleTab === 'history' && selectedAccountId && (
            <button
              type="button"
              aria-label="Consigner une action"
              title="Consigner une action"
              aria-haspopup="dialog"
              aria-expanded={showActionForm}
              onClick={() => setActionFormAccount(selectedAccountId)}
              className="inline-flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-xl bg-primary-blue text-white hover:bg-[#3E5AC8] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary-blue"
            >
              <Icons.Plus size={20} aria-hidden="true" />
            </button>
          )}
          {briefingData && (visibleTab === 'brief' || visibleTab === 'details') && (
            <button
              onClick={() => {
                if (isEditing) {
                  populateEditBuffers(briefingData);
                  setIsEditing(false);
                } else {
                  populateEditBuffers(briefingData);
                  setIsEditing(true);
                }
              }}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold transition-all cursor-pointer ${
                isEditing
                  ? 'bg-zinc-800 text-white dark:bg-zinc-200 dark:text-zinc-900 shadow-xs'
                  : 'bg-white dark:bg-[#2D2A2D] hover:bg-zinc-100 dark:hover:bg-[#383438] text-zinc-700 dark:text-zinc-300 border border-black/5 dark:border-white/5'
              }`}
            >
              {isEditing ? "Annuler l'édition" : "Éditer"}
            </button>
          )}

          {isEditing && (
            <button
              onClick={() => handleSaveBrief(true)}
              disabled={isSaving}
              className="primary-cta px-4 py-2 bg-[#4F6CE8] hover:bg-[#3E5AC8] active:scale-95 text-white text-xs font-bold rounded-xl transition-all shadow-sm cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
            >
              {isSaving ? <Icons.RefreshCw size={13} className="animate-spin" /> : <Icons.Check size={13} />}
              <span>{isSaving ? "Mise à jour..." : "Enregistrer"}</span>
            </button>
          )}

          <button
            onClick={() => fetchBriefing(selectedAccountId, true)}
            disabled={loading || isSaving}
            title="Actualiser les informations publiques de cette entreprise"
            className="p-2 rounded-xl bg-white dark:bg-[#2D2A2D] hover:bg-zinc-100 dark:hover:bg-[#383438] text-zinc-600 dark:text-zinc-300 border border-black/5 dark:border-white/5 cursor-pointer"
          >
            <Icons.RefreshCw size={14} />
          </button>

          <button
            onClick={copyBriefingToClipboard}
            disabled={!briefingData}
            title="Copier le document"
            className="p-2 rounded-xl bg-white dark:bg-[#2D2A2D] hover:bg-zinc-100 dark:hover:bg-[#383438] text-zinc-600 dark:text-zinc-300 border border-black/5 dark:border-white/5 cursor-pointer"
          >
            {copied ? <Icons.Check size={14} className="text-zinc-500" /> : <Icons.Copy size={14} />}
          </button>

          {onLaunchMeetingForAccount && (briefingData || currentAccount) && !isEditing && !error && (
            <button
              onClick={() => onLaunchMeetingForAccount(briefingData?.enterprise_id || currentAccount!.account_id || selectedAccountId.replace('account-', ''))}
              className="primary-cta px-4 py-2 bg-[#4F6CE8] hover:bg-[#3E5AC8] active:scale-95 text-white text-xs font-bold rounded-xl shadow-xs cursor-pointer transition-all flex items-center gap-1.5"
            >
              <Icons.Mic size={14} />
              <span>Démarrer RDV</span>
            </button>
          )}
        </div>
      </div>

      {/* Save Success Banner */}
      {saveSuccess && (
        <div className="mb-4 p-3 rounded-xl bg-zinc-500/10 border border-zinc-500/20 text-zinc-800 dark:text-zinc-300 text-xs font-medium flex items-center gap-2">
          <Icons.Check size={14} className="text-zinc-600" />
          <span>Synthèse et solutions recommandées mises à jour.</span>
        </div>
      )}

      {saveError && (
        <div className="mb-4 p-3 rounded-xl bg-zinc-500/10 border border-zinc-500/20 text-zinc-800 dark:text-zinc-300 text-xs font-medium flex items-center gap-2">
          <Icons.AlertTriangle size={14} className="text-zinc-600" />
          <span>{saveError}</span>
        </div>
      )}

      {/* Account sections use contrast rather than decorative separator lines. */}
      {(briefingData || currentAccount) && (
        <nav aria-label="Sections du compte" className="flex items-center gap-6 overflow-x-auto shrink-0 mb-6">
          {(
            [
              { id: 'brief', label: 'Synthèse & Solutions', resetEdit: false },
              { id: 'details', label: 'Faits & Vigilance', resetEdit: false },
              { id: 'compare', label: 'Comparatif sectoriel', resetEdit: true },
              { id: 'news', label: 'Actualités', resetEdit: true, count: accountNewsCount },
              { id: 'history', label: 'Historique', resetEdit: true },
            ] as const
          ).map((tab) => {
            const isSelected = visibleTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setActiveTab(tab.id);
                  if (tab.resetEdit) setIsEditing(false);
                }}
                aria-current={isSelected ? 'page' : undefined}
                className={`group min-h-11 px-3 py-2 rounded-lg text-[14px] leading-[22px] font-semibold whitespace-nowrap cursor-pointer transition-colors flex items-center gap-1.5 focus-visible:outline-2 focus-visible:outline-[#4F6CE8] focus:text-[#4F6CE8] dark:focus:text-[#7B92F2] ${
                  isSelected
                    ? 'bg-[#ECEAE5] dark:bg-[#3B373D] text-[#4F6CE8] dark:text-[#7B92F2]'
                    : 'text-zinc-600 dark:text-zinc-400 hover:bg-black/5 dark:hover:bg-white/5'
                }`}
              >
                <span>{tab.label}</span>
                {'count' in tab && tab.count > 0 && (
                  <span
                    className={`text-[10px] px-1.5 py-0.5 rounded-full font-mono font-medium transition-colors ${
                      isSelected
                        ? 'bg-[#4F6CE8]/10 text-[#4F6CE8] dark:text-[#7B92F2]'
                        : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400 group-focus:text-[#4F6CE8] dark:group-focus:text-[#7B92F2]'
                    }`}
                  >
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      )}

      {/* 3. LOADING & ERROR STATES */}
      {researchError && <p role="status" className="mb-4 text-[13px] leading-[21px] text-zinc-500 dark:text-zinc-400">{researchError}</p>}
      {!loading && companyResearchNotice(briefingData?.research_job) && (
        <p className="max-w-4xl mx-auto w-full px-6 py-3 text-[13px] leading-[21px] text-zinc-600 dark:text-zinc-300" role="status">
          {companyResearchNotice(briefingData?.research_job)}
        </p>
      )}
      {visibleTab === 'history' ? (
        <div className="mx-auto w-full max-w-4xl pb-12">
          <KamAccountHistoryTab
            key={selectedAccountId}
            accountId={selectedAccountId}
            showForm={showActionForm}
            onCloseForm={() => setActionFormAccount(null)}
          />
        </div>
      ) : loading ? (
        <div className="w-full max-w-4xl mx-auto p-8 space-y-6" role="status" aria-live="polite" aria-busy="true">
          <p className="text-[13px] leading-[21px] text-zinc-500">Préparation de la fiche et vérification des informations publiques…</p>
          <SkeletonBox height={26} width="55%" />
          <SkeletonBox height={89} width="100%" />
          <SkeletonBox height={55} width="85%" />
        </div>
      ) : error ? (
        <div className="p-8 rounded-2xl bg-white dark:bg-[#282528] text-center max-w-md mx-auto my-auto space-y-3 border border-black/5 dark:border-white/5">
          <p className="text-xs text-zinc-500">{error}</p>
          <button
            onClick={() => fetchBriefing(selectedAccountId)}
            className="primary-cta px-4 py-2 bg-[#4F6CE8] text-white rounded-xl text-xs font-semibold cursor-pointer"
          >
            Réessayer
          </button>
        </div>
      ) : briefingData ? (
        <div className={`${visibleTab === 'news' || visibleTab === 'compare' ? 'max-w-5xl' : 'max-w-4xl'} mx-auto w-full pb-12 transition-all`}>
          {briefingData.human_notes && <p role="status" className="mb-4 text-[14px] leading-[23px] text-zinc-500">Vos notes sont enregistrées et restent à valider dans le dossier.</p>}
          {briefingData.canonical && visibleTab === 'brief' && !isEditing && <div className="mb-6"><CoreAccountDetails key={`${selectedAccountId}-${briefingData.canonical.dossier_version}`} accountId={Number(selectedAccountId.replace('account-', ''))} section="summary" /></div>}
          {briefingData.canonical && visibleTab === 'details' && <div className="mb-6"><CoreAccountDetails key={`evidence-${selectedAccountId}-${briefingData.canonical.dossier_version}`} accountId={Number(selectedAccountId.replace('account-', ''))} section="evidence" /></div>}

          {/* ========================================================================= */}
          {/* TAB 1: SINGLE CARD (LIKE A WORD DOCUMENT) - RÉSUMÉ ET SOLUTIONS            */}
          {/* ========================================================================= */}
          {visibleTab === 'brief' && (
            <div className="bg-white dark:bg-[#282528] rounded-2xl p-7 md:p-9 shadow-xs border border-black/5 dark:border-white/5 text-zinc-800 dark:text-zinc-200 animate-in fade-in duration-150">
              
              {/* Executive Summary (No title, flows naturally like a page) */}
              <div className="space-y-4">
                {isEditing ? (
                  <div className="space-y-2">
                    <textarea
                      value={editOverview}
                      onChange={(e) => setEditOverview(e.target.value)}
                      rows={7}
                      className="w-full p-3 rounded-xl bg-[#F6F5F2] dark:bg-[#1E1B1E] border border-black/5 dark:border-white/5 text-sm text-zinc-900 dark:text-zinc-100 outline-none focus:ring-1 focus:ring-[#9B978F] leading-relaxed resize-y"
                      placeholder="Saisissez la synthèse..."
                    />
                    <p className="text-[11px] text-zinc-400">
                      Les notes sont conservées pour validation. Les faits et les offres du dossier restent soumis à leurs preuves.
                    </p>
                  </div>
                ) : summaryOverview && summaryOverview === briefingData.canonical?.overview?.trim() ? null : overviewMatchesFacts ? (
                  <ul aria-label="Informations sur l’entreprise" className="list-disc space-y-2 pl-5 text-golden-body-sm text-zinc-800 select-text dark:text-zinc-200">
                    {summaryFacts.map((fact, index) => (
                      <li key={index}><BriefingFactText text={fact} /></li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm md:text-[15px] leading-relaxed font-normal whitespace-pre-line text-zinc-800 dark:text-zinc-200">
                    {(summaryOverview || "Aucune synthèse disponible.")
                      .replace(/\s*Opportunités et besoins d'infrastructure identifiés par Core AI\s*:[^.]*\.?/gi, '')
                      .replace(/\s*Besoins réels confirmés lors des derniers échanges terrain\s*:[^.]*\.?/gi, '')
                      .replace(/\s*identifiés par Core AI\s*:[^.]*\.?/gi, '')
                      .trim()}
                  </p>
                )}

                {!isEditing && meetingQuestions.length > 0 && (
                  <MeetingPreparation key={selectedAccountId} questions={meetingQuestions} />
                )}

                {/* Points du rapport : Besoins & Besoins anticipés (présentation sobre) */}
                {!isEditing && ((briefingData.real_needs && briefingData.real_needs.length > 0) || (briefingData.predicted_needs && briefingData.predicted_needs.length > 0)) && (
                  <div className="pt-2 pb-1 space-y-3.5 text-sm">
                    {briefingData.real_needs && briefingData.real_needs.length > 0 && (
                      <div className="space-y-1">
                        <div className="font-semibold text-zinc-900 dark:text-white flex items-center gap-2">
                          <span className="w-1.5 h-1.5 rounded-full bg-zinc-800 dark:bg-zinc-200" />
                          <span>Besoins</span>
                        </div>
                        <ul className="pl-5 space-y-1 text-[13px] text-zinc-700 dark:text-zinc-300">
                          {briefingData.real_needs.map((rn, idx) => (
                            <li key={idx} className="list-disc leading-relaxed">
                              <span>{rn.need}</span>
                              {rn.source && (
                                <span className="text-[11px] text-zinc-400 dark:text-zinc-500 font-normal ml-1.5">
                                  ({rn.source})
                                </span>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {briefingData.predicted_needs && briefingData.predicted_needs.length > 0 && (
                      <div className="space-y-1">
                        <div className="font-semibold text-zinc-900 dark:text-white flex items-center gap-2">
                          <span className="w-1.5 h-1.5 rounded-full bg-zinc-800 dark:bg-zinc-200" />
                          <span>Besoins anticipés</span>
                        </div>
                        <ul className="pl-5 space-y-1 text-[13px] text-zinc-700 dark:text-zinc-300">
                          {briefingData.predicted_needs.map((pn, idx) => (
                            <li key={idx} className="list-disc leading-relaxed">
                              <span>{pn.need}</span>
                              {pn.reason && (
                                <span className="text-[11px] text-zinc-400 dark:text-zinc-500 font-normal ml-1.5">
                                  — {pn.reason}
                                </span>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Seamless transition within the SAME card */}
              <div className="my-6" />

              {/* Sub-Tabs: Solutions recommandées vs Produits implantés */}
              <div className="space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSolutionsTab('recommended')}
                      className={`pb-2 px-1 text-sm font-bold flex items-center gap-2 transition-colors relative cursor-pointer ${
                        solutionsTab === 'recommended'
                          ? 'text-zinc-900 dark:text-white border-b-2 border-[#4F6CE8]'
                          : 'text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-300'
                      }`}
                    >
                      
                      <span>{briefingData.recommended_solutions?.length ? 'Solutions recommandées' : 'Pistes à qualifier'}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400 font-mono font-medium">
                        {displayedSolutions.length}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setSolutionsTab('installed')}
                      className={`pb-2 px-1 text-sm font-bold flex items-center gap-2 transition-colors relative cursor-pointer ${
                        solutionsTab === 'installed'
                          ? 'text-zinc-900 dark:text-white border-b-2 border-[#4F6CE8]'
                          : 'text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-300'
                      }`}
                    >
                      
                      <span>Produits implantés</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400 font-mono font-medium">
                        {installedOffers.length}
                      </span>
                    </button>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-auto">
                    {solutionsTab === 'recommended' && !isEditing && (
                      <div className="flex items-center gap-2.5">
                        <button
                          type="button"
                          onClick={() => handleSaveBrief(true)}
                          disabled={isSaving}
                          className="text-xs text-[#787570] hover:underline cursor-pointer flex items-center gap-1"
                        >
                          <Icons.RefreshCw size={11} className={isSaving ? "animate-spin" : ""} />
                          <span>{isSaving ? "Réactualisation..." : "Réactualiser"}</span>
                        </button>

                        <button
                          type="button"
                          onClick={handleOpenTechnicalModal}
                          className="px-2.5 py-1 rounded-lg bg-zinc-100 hover:bg-zinc-200 dark:bg-white/10 dark:hover:bg-white/15 text-zinc-800 dark:text-zinc-200 text-xs font-medium flex items-center gap-1.5 cursor-pointer transition-colors shadow-2xs"
                          title="Générer et consulter la fiche technique pour le technicien"
                        >
                          <Icons.FileText size={12} className="text-[#4F6CE8]" />
                          <span>Fiche technique</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => { setActiveTab('compare'); setIsEditing(false); }}
                          className="px-2.5 py-1 rounded-lg bg-zinc-100 hover:bg-zinc-200 dark:bg-white/10 dark:hover:bg-white/15 text-zinc-800 dark:text-zinc-200 text-xs font-medium cursor-pointer transition-colors shadow-2xs"
                          title="Comparer ce compte avec les pairs du même secteur"
                        >
                          <span>Comparer</span>
                        </button>
                      </div>
                    )}

                    {solutionsTab === 'installed' && (
                      <button
                        type="button"
                        onClick={() => setShowAddInstalledModal(true)}
                        className="px-3 py-1.5 rounded-lg bg-[#4F6CE8] hover:bg-[#435ec9] text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer transition-colors shadow-xs"
                      >
                        <Icons.Plus size={13} />
                        <span>Ajouter un produit</span>
                      </button>
                    )}
                  </div>
                </div>

                {/* Sub-tab 1: Solutions recommandées */}
                {solutionsTab === 'recommended' && (
                  <div>
                    {isEditing ? (
                      <div className="space-y-4">
                        {editSolutions.map((sol, idx) => (
                          <div key={idx} className="p-3.5 rounded-xl bg-[#F6F5F2] dark:bg-[#1E1B1E] space-y-2">
                            <div className="flex items-center justify-between gap-3">
                              <input
                                type="text"
                                value={sol.name}
                                onChange={(e) => {
                                  const updated = [...editSolutions];
                                  updated[idx] = { ...updated[idx], name: e.target.value };
                                  setEditSolutions(updated);
                                }}
                                placeholder="Nom de l'offre"
                                className="flex-1 px-3 py-1.5 rounded-lg bg-white dark:bg-black/30 border border-black/5 text-xs font-bold outline-none"
                              />
                              <input
                                type="text"
                                value={sol.category}
                                onChange={(e) => {
                                  const updated = [...editSolutions];
                                  updated[idx] = { ...updated[idx], category: e.target.value };
                                  setEditSolutions(updated);
                                }}
                                placeholder="Catégorie"
                                className="w-32 px-2.5 py-1.5 rounded-lg bg-white dark:bg-black/30 border border-black/5 text-xs outline-none"
                              />
                              <button
                                onClick={() => setEditSolutions(editSolutions.filter((_, i) => i !== idx))}
                                className="p-1.5 text-zinc-400 hover:text-zinc-500 cursor-pointer"
                                title="Supprimer"
                              >
                                <Icons.Trash2 size={14} />
                              </button>
                            </div>
                            <textarea
                              value={sol.description}
                              onChange={(e) => {
                                const updated = [...editSolutions];
                                updated[idx] = { ...updated[idx], description: e.target.value };
                                setEditSolutions(updated);
                              }}
                              rows={2}
                              placeholder="Description de la solution..."
                              className="w-full p-2.5 rounded-lg bg-white dark:bg-black/30 border border-black/5 text-xs outline-none resize-y"
                            />
                          </div>
                        ))}

                        {/* Auto-completion & Search Input for New Solution */}
                        <div className="p-4 rounded-xl bg-[#F6F5F2] dark:bg-[#1E1B1E] space-y-3 relative">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[11px] font-bold text-zinc-600 dark:text-zinc-400 uppercase tracking-wider">
                              Ajouter une solution Orange
                            </span>
                            <button
                              type="button"
                              onClick={() => handleSearchCatalog(newSolName)}
                              className="text-xs text-[#787570] hover:underline cursor-pointer flex items-center gap-1 font-semibold"
                            >
                              <Icons.Search size={12} />
                              <span>Parcourir le catalogue</span>
                            </button>
                          </div>

                          <div className="flex items-center gap-2 relative">
                            {/* Auto-completing Input Field */}
                            <div className="relative flex-1">
                              <input
                                type="text"
                                value={newSolName}
                                onChange={(e) => {
                                  setNewSolName(e.target.value);
                                  setShowCatalogSuggestions(true);
                                }}
                                onFocus={() => {
                                  if (newSolName.trim().length > 0) setShowCatalogSuggestions(true);
                                }}
                                placeholder="Tapez le nom d'une solution (ex: Fibre, SD-WAN, CyberSOC)..."
                                className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-black/30 border border-black/5 text-xs outline-none focus:ring-2 focus:ring-[#9B978F]"
                              />

                              {/* Search Button Next to Input */}
                              <button
                                type="button"
                                onClick={() => handleSearchCatalog(newSolName)}
                                title="Rechercher dans le catalogue"
                                className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 rounded-lg bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-600 dark:text-zinc-300 transition-colors cursor-pointer"
                              >
                                <Icons.Search size={13} />
                              </button>

                              {/* Floating Auto-completion Suggestions Dropdown */}
                              {showCatalogSuggestions && matchingSuggestions.length > 0 && (
                                <div className="absolute left-0 right-0 top-full mt-1.5 z-30 bg-white dark:bg-[#282528] rounded-xl shadow-lg border border-black/5 dark:border-white/10 max-h-56 overflow-y-auto divide-y divide-black/5 dark:divide-white/5 animate-in fade-in duration-100">
                                  {matchingSuggestions.map((item, i) => (
                                    <button
                                      key={i}
                                      type="button"
                                      onClick={() => selectCatalogOffer(item)}
                                      className="w-full px-3.5 py-2.5 text-left hover:bg-zinc-50 dark:hover:bg-black/20 transition-colors flex items-center justify-between gap-2 cursor-pointer"
                                    >
                                      <div>
                                        <div className="text-xs font-bold text-zinc-900 dark:text-white">
                                          {item.name}
                                        </div>
                                        <div className="text-[11px] text-zinc-500 truncate max-w-sm">
                                          {item.description}
                                        </div>
                                      </div>
                                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 shrink-0 font-semibold">
                                        {item.category}
                                      </span>
                                    </button>
                                  ))}
                                </div>
                              )}
                            </div>

                            <input
                              type="text"
                              value={newSolCategory}
                              onChange={(e) => setNewSolCategory(e.target.value)}
                              placeholder="Catégorie"
                              className="w-32 px-3 py-2.5 rounded-xl bg-white dark:bg-black/30 border border-black/5 text-xs outline-none"
                            />
                          </div>

                          <div className="flex items-center gap-2">
                            <input
                              type="text"
                              value={newSolDesc}
                              onChange={(e) => setNewSolDesc(e.target.value)}
                              placeholder="Description et valeur ajoutée..."
                              className="flex-1 px-3.5 py-2 rounded-xl bg-white dark:bg-black/30 border border-black/5 text-xs outline-none"
                            />
                            <button
                              type="button"
                              onClick={() => {
                                if (newSolName.trim()) {
                                  setEditSolutions([
                                    ...editSolutions,
                                    {
                                      id: String(editSolutions.length + 1),
                                      name: newSolName.trim(),
                                      category: newSolCategory.trim() || 'Orange Business',
                                      description: newSolDesc.trim() || 'Solution adaptée au compte.',
                                      sla: newSolSla || 'SLA 99.9%',
                                    },
                                  ]);
                                  setNewSolName('');
                                  setNewSolDesc('');
                                  setNewSolCategory('');
                                  setShowCatalogSuggestions(false);
                                }
                              }}
                              disabled={!newSolName.trim()}
                              className="px-4 py-2 bg-zinc-900 hover:bg-zinc-800 text-white rounded-xl text-xs font-semibold cursor-pointer disabled:opacity-40 flex items-center gap-1.5 shrink-0"
                            >
                              <Icons.Plus size={13} />
                              <span>Ajouter</span>
                            </button>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-4">
                        {!briefingData.recommended_solutions?.length && (
                          <p className="text-[14px] leading-[1.618] text-zinc-600 dark:text-zinc-400">
                            {displayedSolutions.length
                              ? 'Ces pistes partent de l’activité renseignée. Confirmez les usages et les services existants avant de retenir une offre.'
                              : 'Précisez les usages et les difficultés rencontrées pendant le rendez-vous pour identifier les offres pertinentes.'}
                          </p>
                        )}
                        {displayedSolutions.map((sol, idx) => (
                          <div
                            key={idx}
                            className="flex flex-col sm:flex-row sm:items-start justify-between gap-2 pb-3.5"
                          >
                            <div className="space-y-1 flex-1">
                              <div className="flex items-center gap-2">
                                <span className="text-[11px] font-semibold text-zinc-500 uppercase">
                                  {sol.category}
                                </span>
                                <span className="text-[11px] font-bold text-zinc-900 dark:text-white">
                                  {sol.name}
                                </span>
                              </div>
                              <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed">
                                {sol.description}
                              </p>
                            </div>

                            {sol.sla && (
                              <span className="text-[11px] font-medium text-zinc-600 dark:text-zinc-400 shrink-0 self-start sm:self-auto">
                                {sol.sla}
                              </span>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Sub-tab 2: Produits implantés */}
                {solutionsTab === 'installed' && (
                  <div className="space-y-3">
                    {installedError && <p role="alert" className="text-[14px] leading-[1.618]">{installedError}</p>}
                    {loadingInstalled ? (
                      <div className="space-y-3" aria-label="Chargement du parc installé">
                        <SkeletonBox height={72} />
                        <SkeletonBox height={72} />
                      </div>
                    ) : installedOffers.length === 0 ? (
                      <div className="py-8 px-4 rounded-xl border border-dashed border-black/10 dark:border-white/10 text-center space-y-3 bg-[#FBFBFA] dark:bg-[#1C1A1C]">
                        <div className="w-10 h-10 rounded-full bg-[#4F6CE8]/10 text-[#4F6CE8] flex items-center justify-center mx-auto">
                          <Icons.Layers size={18} />
                        </div>
                        <div className="space-y-1">
                          <p className="text-xs font-bold text-zinc-900 dark:text-white">
                            Aucun produit implanté répertorié
                          </p>
                          <p className="text-[11px] text-zinc-500 max-w-sm mx-auto">
                            Référencez les solutions actives chez ce client ou enregistrez un compte-rendu de visite mentionnant un contrat signé pour une mise à jour automatique.
                          </p>
                        </div>
                        <button
                          type="button"
                          onClick={() => setShowAddInstalledModal(true)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white dark:bg-[#282528] border border-black/10 dark:border-white/10 text-xs font-semibold text-zinc-800 dark:text-zinc-200 hover:border-[#4F6CE8] transition-colors cursor-pointer"
                        >
                          <Icons.Plus size={13} className="text-[#4F6CE8]" />
                          <span>Ajouter le premier produit</span>
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {installedOffers.map((offer) => {
                          const statusLabels: Record<string, { label: string; color: string }> = {
                            UNKNOWN: { label: 'Statut non renseigné', color: 'bg-black/5 dark:bg-white/5 text-zinc-600 dark:text-zinc-300' },
                            INACTIVE: { label: 'Inactif dans le CRM', color: 'bg-black/5 dark:bg-white/5 text-zinc-600 dark:text-zinc-300' },
                            ACTIVE: { label: 'En service', color: 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border-emerald-500/20' },
                            PENDING_ACTIVATION: { label: 'En déploiement', color: 'bg-black/5 dark:bg-white/5 text-zinc-600 dark:text-zinc-300' },
                            SUSPENDED: { label: 'Suspendu', color: 'bg-black/5 dark:bg-white/5 text-zinc-600 dark:text-zinc-300' },
                            EXPIRED: { label: 'À échéance', color: 'bg-black/5 dark:bg-white/5 text-zinc-600 dark:text-zinc-300' },
                            TERMINATED: { label: 'Résilié', color: 'bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/20' },
                          };
                          const statusKey = offer.contract_status || 'ACTIVE';
                          const statusInfo = statusLabels[statusKey] || {
                            label: statusKey,
                            color: 'bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/20',
                          };

                          return (
                            <div
                              key={offer.id}
                              className="p-3.5 rounded-xl bg-[#F6F5F2] dark:bg-[#1E1B1E] border border-black/5 dark:border-white/5 flex flex-col gap-2.5 transition-all"
                            >
                              <div className="flex items-start justify-between gap-3">
                                <div className="space-y-1 flex-1">
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span className="text-[10px] font-medium text-zinc-400 uppercase tracking-wider">
                                      {offer.category}
                                    </span>
                                    <span className={`px-2 py-0.5 rounded-md text-[10px] font-medium border ${statusInfo.color}`}>
                                      {statusInfo.label}
                                    </span>
                                  </div>
                                  <h4 className="text-xs font-bold text-zinc-900 dark:text-white">
                                    {offer.installed_offer_name}
                                  </h4>
                                </div>

                                <button
                                  type="button"
                                  onClick={() => handleDeleteInstalledOffer(offer.id)}
                                  title="Supprimer ce produit implanté"
                                  className="p-1.5 text-zinc-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/30 rounded-lg transition-colors cursor-pointer"
                                >
                                  <Icons.Trash2 size={13} />
                                </button>
                              </div>

                              {/* Attributes Row */}
                              <div className="flex flex-wrap items-center gap-3 pt-1 text-[11px] text-zinc-600 dark:text-zinc-400 border-t border-black/5 dark:border-white/5">
                                {offer.bandwidth_mbps && (
                                  <span className="flex items-center gap-1 font-mono font-medium">
                                    <Icons.Activity size={12} className="text-[#4F6CE8]" />
                                    <span>{offer.bandwidth_mbps} Mbps</span>
                                  </span>
                                )}
                                {offer.monthly_cost_mrr && Number(offer.monthly_cost_mrr) > 0 && (
                                  <span className="flex items-center gap-1 font-mono font-medium">
                                    <Icons.FileText size={12} className="text-zinc-400" />
                                    <span>{Number(offer.monthly_cost_mrr).toLocaleString('fr-FR')} USD/mois</span>
                                  </span>
                                )}
                                {offer.active_licenses_count && offer.active_licenses_count > 1 && (
                                  <span className="flex items-center gap-1">
                                    <Icons.Users size={12} className="text-zinc-400" />
                                    <span>{offer.active_licenses_count} licences</span>
                                  </span>
                                )}
                                {offer.contract_end_date && (
                                  <span className="flex items-center gap-1">
                                    <Icons.Calendar size={12} className="text-zinc-400" />
                                    <span>Échéance : {offer.contract_end_date}</span>
                                  </span>
                                )}
                                {offer.technical_equipment && (
                                  <span className="flex items-center gap-1 text-zinc-500 truncate max-w-xs" title={offer.technical_equipment}>
                                    <Icons.Server size={12} className="text-zinc-400" />
                                    <span className="truncate">{offer.technical_equipment}</span>
                                  </span>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}
              </div>

            </div>
          )}

          {/* ========================================================================= */}
          {/* TAB 2: SINGLE CLEAN CARD - FAITS, VIGILANCE ET MANQUES                    */}
          {/* ========================================================================= */}
          {visibleTab === 'details' && (
            <div className="bg-white dark:bg-[#282528] rounded-2xl p-7 md:p-9 shadow-xs border border-black/5 dark:border-white/5 space-y-8 animate-in fade-in duration-150">
              <KamCrmHistory key={selectedAccountId} accountId={selectedAccountId} />
              
              {/* Faits clés : seulement ceux que le dossier du Core AI n'affiche pas déjà */}
              {(isEditing || !briefingData.canonical || extraFacts.length > 0) && <div className="space-y-3">
                <h3 className="text-sm font-bold text-zinc-900 dark:text-white uppercase tracking-wider">
                  Faits clés
                </h3>

                {isEditing ? (
                  <div className="space-y-2">
                    {editKeyFacts.map((factText, idx) => (
                      <div key={idx} className="flex items-center gap-2">
                        <input
                          type="text"
                          value={factText}
                          onChange={(e) => {
                            const updated = [...editKeyFacts];
                            updated[idx] = e.target.value;
                            setEditKeyFacts(updated);
                          }}
                          className="flex-1 p-2 rounded-lg bg-[#F6F5F2] dark:bg-[#1E1B1E] text-xs outline-none"
                        />
                        <button
                          onClick={() => setEditKeyFacts(editKeyFacts.filter((_, i) => i !== idx))}
                          className="p-1.5 text-zinc-400 hover:text-zinc-500 cursor-pointer"
                        >
                          <Icons.Trash2 size={14} />
                        </button>
                      </div>
                    ))}
                    <div className="flex items-center gap-2 pt-1">
                      <input
                        type="text"
                        value={newFactText}
                        onChange={(e) => setNewFactText(e.target.value)}
                        placeholder="Nouveau fait clé..."
                        className="flex-1 px-3 py-2 rounded-lg bg-[#F6F5F2] dark:bg-[#1E1B1E] text-xs outline-none"
                      />
                      <button
                        onClick={() => {
                          if (newFactText.trim()) {
                            setEditKeyFacts([...editKeyFacts, newFactText.trim()]);
                            setNewFactText('');
                          }
                        }}
                        disabled={!newFactText.trim()}
                        className="px-3 py-2 bg-zinc-900 text-white rounded-lg text-xs font-semibold cursor-pointer disabled:opacity-40"
                      >
                        Ajouter
                      </button>
                    </div>
                  </div>
                ) : (
                  <ul className="space-y-2 text-xs text-zinc-700 dark:text-zinc-300">
                    {extraFacts.length > 0 ? (
                      extraFacts.map((fact, idx) => (
                        <li key={idx} className="flex items-start gap-2.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-zinc-400 shrink-0 mt-1.5" />
                          <span className="leading-relaxed"><BriefingFactText text={fact.text} /></span>
                        </li>
                      ))
                    ) : (
                      <li className="text-zinc-400 italic">Aucun fait clé renseigné.</li>
                    )}
                  </ul>
                )}
              </div>}



              {/* Contradictions & Points de vigilance */}
             


              {/* Informations manquantes : même principe que les faits clés */}
              {(isEditing || !briefingData.canonical || extraGaps.length > 0) && <div className="space-y-3">
                <h3 className="text-sm font-bold text-zinc-900 dark:text-white uppercase tracking-wider">
                  Informations manquantes
                </h3>

                {isEditing ? (
                  <div className="space-y-2">
                    {editGaps.map((gapText, idx) => (
                      <div key={idx} className="flex items-center gap-2">
                        <input
                          type="text"
                          value={gapText}
                          onChange={(e) => {
                            const updated = [...editGaps];
                            updated[idx] = e.target.value;
                            setEditGaps(updated);
                          }}
                          className="flex-1 p-2 rounded-lg bg-[#F6F5F2] dark:bg-[#1E1B1E] text-xs outline-none"
                        />
                        <button
                          onClick={() => setEditGaps(editGaps.filter((_, i) => i !== idx))}
                          className="p-1.5 text-zinc-400 hover:text-zinc-500 cursor-pointer"
                        >
                          <Icons.Trash2 size={14} />
                        </button>
                      </div>
                    ))}
                    <div className="flex items-center gap-2 pt-1">
                      <input
                        type="text"
                        value={newGapText}
                        onChange={(e) => setNewGapText(e.target.value)}
                        placeholder="Information manquante..."
                        className="flex-1 px-3 py-2 rounded-lg bg-[#F6F5F2] dark:bg-[#1E1B1E] text-xs outline-none"
                      />
                      <button
                        onClick={() => {
                          if (newGapText.trim()) {
                            setEditGaps([...editGaps, newGapText.trim()]);
                            setNewGapText('');
                          }
                        }}
                        disabled={!newGapText.trim()}
                        className="px-3 py-2 bg-zinc-900 text-white rounded-lg text-xs font-semibold cursor-pointer disabled:opacity-40"
                      >
                        Ajouter
                      </button>
                    </div>
                  </div>
                ) : (
                  <ul className="space-y-2 text-xs text-zinc-700 dark:text-zinc-300">
                    {extraGaps.length > 0 ? (
                      extraGaps.map((gap, idx) => (
                        <li key={idx} className="flex items-start gap-2.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-zinc-500 shrink-0 mt-1.5" />
                          <span className="leading-relaxed">{gap}</span>
                        </li>
                      ))
                    ) : (
                      <li className="text-zinc-400 italic">Aucune information manquante critique.</li>
                    )}
                  </ul>
                )}
              </div>}

              {/* Minimalist Collapsed Sources Link */}
              {(briefingData.evidence?.length || briefingData.sources?.length) ? (
                <div className="pt-4 border-t border-black/5 dark:border-white/5">
                  <button
                    onClick={() => setShowSourcesDrawer(!showSourcesDrawer)}
                    className="text-xs text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-200 transition-colors cursor-pointer flex items-center gap-1.5"
                  >
                    <span>{showSourcesDrawer ? "Masquer les sources" : `Voir les sources (${briefingData.evidence?.length || 0})`}</span>
                    {showSourcesDrawer ? <Icons.ChevronUp size={13} /> : <Icons.ChevronDown size={13} />}
                  </button>

                  {showSourcesDrawer && (
                    <div className="mt-3 space-y-2">
                      {(briefingData.evidence || []).map((item) => (
                        <div key={item.evidence_id} className="text-xs text-zinc-600 dark:text-zinc-400 flex items-center gap-2">
                          <span className="font-mono text-[10px] text-zinc-400">[{item.evidence_id}]</span>
                          <a
                            href={item.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="hover:underline text-zinc-600 dark:text-zinc-400 truncate max-w-sm inline-flex items-center gap-1"
                          >
                            <span>{item.title || item.publisher}</span>
                            <Icons.ExternalLink size={10} />
                          </a>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ) : null}

            </div>
          )}

          {visibleTab === 'compare' && (
            <KamAccountComparisonSection
              enterpriseId={selectedAccountId}
              enterpriseName={briefingData?.enterprise_name || currentAccount?.account_name}
              sector={briefingData?.company?.activity_arsp || currentAccount?.briefing?.industry || ''}
              initialPeerId={initialPeerId}
              onViewInstalledOffers={() => {
                setSolutionsTab('installed');
                setActiveTab('brief');
              }}
            />
          )}

          {visibleTab === 'news' && (
            <KamAccountNewsTab
              accountId={selectedAccountId}
              accountName={briefingData?.enterprise_name || currentAccount?.account_name || 'Entreprise'}
              sector={briefingData?.company?.activity_arsp || currentAccount?.briefing?.industry || ''}
              onLaunchMeeting={onLaunchMeetingForAccount}
              onNewsCountChange={setAccountNewsCount}
            />
          )}

        </div>
      ) : null}

      {/* ========================================================================= */}
      {/* CATALOG SEARCH MODAL (SEARCH BUTTON NEXT TO INPUT)                        */}
      {/* ========================================================================= */}
      {showCatalogModal && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white dark:bg-[#282528] rounded-2xl w-full max-w-xl p-6 shadow-2xl border border-black/10 dark:border-white/10 space-y-4 max-h-[85vh] flex flex-col animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3 border-b border-black/5 dark:border-white/5">
              <div className="flex items-center gap-2">
                <Icons.Search size={16} className="text-[#787570]" />
                <h3 className="text-sm font-bold text-zinc-900 dark:text-white">
                  Rechercher dans le Catalogue Orange Business
                </h3>
              </div>
              <button
                onClick={() => setShowCatalogModal(false)}
                className="p-1.5 text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-200 rounded-lg cursor-pointer"
              >
                <Icons.X size={16} />
              </button>
            </div>

            {/* Modal Search Input */}
            <div className="flex items-center gap-2">
              <div className="relative flex-1">
                <input
                  type="text"
                  value={catalogModalQuery}
                  onChange={(e) => setCatalogModalQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') handleSearchCatalog(catalogModalQuery);
                  }}
                  placeholder="Rechercher (ex: Fibre, SD-WAN, Datacenter, CyberSOC, VoIP)..."
                  className="w-full px-4 py-2.5 pl-9 rounded-xl bg-[#F6F5F2] dark:bg-[#1E1B1E] text-xs outline-none focus:ring-2 focus:ring-[#9B978F]"
                />
                <div className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400 pointer-events-none">
                  <Icons.Search size={14} />
                </div>
              </div>
              <button
                onClick={() => handleSearchCatalog(catalogModalQuery)}
                disabled={isSearchingCatalog}
                className="px-4 py-2.5 bg-[#55524E] hover:bg-[#55524E] text-white text-xs font-semibold rounded-xl cursor-pointer disabled:opacity-50 flex items-center gap-1.5 shrink-0"
              >
                {isSearchingCatalog ? <Icons.RefreshCw size={13} className="animate-spin" /> : <Icons.Search size={13} />}
                <span>Chercher</span>
              </button>
            </div>

            {/* Results List */}
            <div className="flex-1 overflow-y-auto divide-y divide-black/5 dark:divide-white/5 space-y-2 pr-1">
              {isSearchingCatalog ? (
                <div className="py-8 text-center text-xs text-zinc-400">
                  <Icons.RefreshCw size={20} className="animate-spin text-[#787570] mx-auto mb-2" />
                  <span>Recherche dans l&apos;index catalogue...</span>
                </div>
              ) : catalogSearchResults.length > 0 ? (
                catalogSearchResults.map((result, i: number) => {
                  const offerName = result.nom_offre || result.name || result.titre;
                  const offerCat = result.categorie || result.category || 'Orange Business';
                  const offerDesc = result.description_commerciale || result.description || result.resume || '';
                  const offerSla = result.sla || 'SLA 99.9% · GTR 4h';

                  return (
                    <div
                      key={i}
                      className="p-3 rounded-xl hover:bg-[#F6F5F2] dark:hover:bg-black/20 transition-colors flex items-center justify-between gap-3 text-xs"
                    >
                      <div className="space-y-1 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 font-semibold">
                            {offerCat}
                          </span>
                          <strong className="text-zinc-900 dark:text-white font-bold">
                            {offerName}
                          </strong>
                        </div>
                        <p className="text-[11px] text-zinc-600 dark:text-zinc-400 line-clamp-2">
                          {offerDesc}
                        </p>
                        <span className="text-[10px] text-zinc-600 dark:text-zinc-400 font-medium block">
                          {offerSla}
                        </span>
                      </div>

                      <button
                        onClick={() =>
                          selectCatalogOffer({
                            name: offerName,
                            category: offerCat,
                            description: offerDesc,
                            sla: offerSla,
                          })
                        }
                        className="px-3 py-1.5 bg-[#55524E] hover:bg-[#55524E] active:scale-95 text-white rounded-lg text-[11px] font-bold cursor-pointer shrink-0 transition-all"
                      >
                        Sélectionner
                      </button>
                    </div>
                  );
                })
              ) : (
                <div className="py-8 text-center text-xs text-zinc-400">
                  Aucune offre trouvée pour ce terme.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Modal: Ajouter un produit implanté */}
      {showAddInstalledModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4 animate-in fade-in duration-150">
          <div className="bg-white dark:bg-[#1E1B1E] rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-black/10 dark:border-white/10 space-y-5 animate-in zoom-in-95 duration-150">
            <div className="flex items-start justify-between gap-3 border-b border-black/5 dark:border-white/5 pb-3">
              <div>
                <h3 className="text-base font-bold text-zinc-900 dark:text-white flex items-center gap-2">
                  <Icons.Plus size={16} className="text-[#4F6CE8]" />
                  <span>Ajouter un produit implanté</span>
                </h3>
                <p className="text-xs text-zinc-500 mt-0.5">
                  Référencez une solution actuellement déployée ou en service chez ce compte.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowAddInstalledModal(false)}
                className="p-1.5 text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-200 rounded-lg transition-colors cursor-pointer"
                title="Fermer"
              >
                <Icons.X size={16} />
              </button>
            </div>

            <form onSubmit={handleAddInstalledOffer} className="space-y-4">
              <label className="block space-y-2 text-[13px] leading-[1.618] text-zinc-700 dark:text-zinc-300">
                <span>Solution du comparatif sectoriel</span>
                <select value={newInstalledPillar} className="w-full rounded-full bg-[#F6F5F2] dark:bg-[#242124] px-4 py-3 border-0 outline-none focus-visible:ring-2 focus-visible:ring-[#4F6CE8]"
                  onChange={event => {
                    const option = sectorOptions.find(item => item.id === event.target.value);
                    setNewInstalledPillar(event.target.value);
                    if (option) { setNewInstalledName(option.name); setNewInstalledCategory(option.category); }
                  }}>
                  <option value="">Autre solution / saisie libre</option>
                  {sectorOptions.map(option => <option key={option.id} value={option.id}>{option.name}</option>)}
                </select>
                <p>Choisissez le même domaine que dans le comparatif, puis renseignez le produit réellement en service.</p>
              </label>
              {installedError && <p role="alert" className="text-[14px] leading-[1.618]">{installedError}</p>}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                  Nom de la solution ou offre *
                </label>
                <input
                  type="text"
                  required
                  value={newInstalledName}
                  onChange={(e) => setNewInstalledName(e.target.value)}
                  placeholder="Ex : Connect Entreprise Fibre 1Gbps, Business VPN..."
                  className="w-full px-3.5 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Fournisseur
                  </label>
                  <select
                    value={newInstalledProvider}
                    onChange={(e) => setNewInstalledProvider(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  >
                    <option value="ORANGE_BUSINESS">Orange Business</option>
                    <option value="CONCURRENT">Opérateur tiers / Concurrent</option>
                    <option value="AUTRE">Autre prestataire / Solution interne</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Catégorie
                  </label>
                  <select
                    value={newInstalledCategory}
                    disabled={!!newInstalledPillar}
                    onChange={(e) => setNewInstalledCategory(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  >
                    {newInstalledPillar && <option value={newInstalledCategory}>{newInstalledCategory}</option>}
                    <option value="Connectivité">Connectivité & Réseaux</option>
                    <option value="Cybersécurité">Cybersécurité</option>
                    <option value="Cloud & Data">Cloud & Datacenter</option>
                    <option value="Collaboration">Collaboration & Voix</option>
                    <option value="Mobilité">Mobilité Entreprise</option>
                    <option value="Sur-mesure">Offre Sur-Mesure</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Statut du contrat
                  </label>
                  <select
                    value={newInstalledStatus}
                    onChange={(e) => setNewInstalledStatus(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  >
                    <option value="ACTIVE">En service (Actif)</option>
                    <option value="PENDING_ACTIVATION">En cours de déploiement</option>
                    <option value="SUSPENDED">Suspendu</option>
                    <option value="EXPIRED">Arrivé à échéance</option>
                    <option value="TERMINATED">Résilié</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Débit (Mbps)
                  </label>
                  <input
                    type="number"
                    min="0"
                    value={newInstalledBandwidth}
                    onChange={(e) => setNewInstalledBandwidth(e.target.value)}
                    placeholder="Ex : 1000"
                    className="w-full px-3.5 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Coût mensuel (MRR en USD)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={newInstalledMrr}
                    onChange={(e) => setNewInstalledMrr(e.target.value)}
                    placeholder="Ex : 1450"
                    className="w-full px-3.5 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Postes / Licences / SIM
                  </label>
                  <input
                    type="number"
                    min="1"
                    value={newInstalledLicenses}
                    onChange={(e) => setNewInstalledLicenses(e.target.value)}
                    placeholder="Ex : 50"
                    className="w-full px-3.5 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Échéance contrat
                  </label>
                  <input
                    type="date"
                    value={newInstalledEndDate}
                    onChange={(e) => setNewInstalledEndDate(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
                    Équipements & CPE
                  </label>
                  <input
                    type="text"
                    value={newInstalledEquipment}
                    onChange={(e) => setNewInstalledEquipment(e.target.value)}
                    placeholder="Ex : Routeur Cisco ISR 4331, ONT..."
                    className="w-full px-3.5 py-2 rounded-xl bg-[#F6F5F2] dark:bg-black/30 border border-black/5 dark:border-white/5 text-xs text-zinc-900 dark:text-white outline-none focus:ring-1 focus:ring-[#4F6CE8]"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-3 border-t border-black/5 dark:border-white/5">
                <button
                  type="button"
                  onClick={() => setShowAddInstalledModal(false)}
                  disabled={isSubmittingInstalled}
                  className="px-4 py-2 rounded-xl border border-black/10 dark:border-white/10 text-xs font-semibold text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 transition-colors cursor-pointer"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingInstalled || !newInstalledName.trim()}
                  className="px-4 py-2 rounded-xl bg-[#4F6CE8] hover:bg-[#435ec9] text-white text-xs font-semibold flex items-center gap-1.5 transition-colors cursor-pointer disabled:opacity-50"
                >
                  {isSubmittingInstalled ? (
                    <Icons.RefreshCw size={13} className="animate-spin" />
                  ) : (
                    <Icons.Check size={13} />
                  )}
                  <span>{isSubmittingInstalled ? "Enregistrement..." : "Ajouter le produit"}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal Fiche Technique Télécom pour Déploiement Terrain */}
      <KamTechnicalSheetModal
        isOpen={showTechnicalModal}
        onClose={() => setShowTechnicalModal(false)}
        specs={technicalSpecs}
        isLoading={loadingTechnicalSpecs}
        isRegenerating={regeneratingTechnicalSpecs}
        onRegenerate={() => fetchTechnicalSpecs(true)}
        onDownloadPdf={handleDownloadTechnicalPdf}
        enterpriseName={briefingData?.enterprise_name || 'Entreprise'}
      />

    </div>
  );
}
