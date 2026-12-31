import type { CanonicalAccount } from './CanonicalBundleView';

export type TrackingLevel = 'UNKNOWN' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type Focus = '' | 'risk' | 'renewal' | 'review' | 'incomplete';

export interface TrackingSignal { code: string; label: string; source: string; major: boolean; basis: 'declared' | 'validated' }
export interface Tracking {
  level: TrackingLevel;
  basis: 'declared' | 'validated';
  signals: TrackingSignal[];
  action: string | null;
  renewal_days: number | null;
  days_without_action: number | null;
  next_action_at: string | null;
}
export interface Completeness { known: number; total: number; missing: string[] }

export interface CoreAccountRow {
  id: number; name: string; sector: string; city: string; stage: string | null;
  sources: number; confirmed_needs: number; to_review: number;
  completeness: Completeness; tracking: Tracking;
}
export interface CorePortfolio {
  summary: Record<string, number>;
  focus_counts: Record<Exclude<Focus, ''>, number>;
  accounts: CoreAccountRow[];
  total: number;
  next_offset: number | null;
}
export interface PublicStatement {
  id: string; text: string; identity_confirmed: boolean;
  sources: { title: string; url: string; collected_at: string | null }[];
}
export interface InformationItem {
  field: string; label: string; question: string;
  state: 'known' | 'to_confirm' | 'missing';
  value: string | number | null;
  record_id: string | null;
}
export interface CommercialSignal {
  code: string; label: string; hypothesis: string; question: string; status: 'to_explore';
  statement_ids: string[]; announced_on: string | null; to_refresh: boolean;
  offers: { service_id: string; name: string; reason: string; source_url: string; to_check: string | null }[];
}
export interface CoreAccountDetail {
  account: CanonicalAccount;
  next_action: string;
  tracking: Tracking;
  completeness: Completeness;
  profile: { field: string; label: string; value: string | number; status: string }[];
  information: InformationItem[];
  meddpicc: { field: string; label: string; documented: boolean }[];
  installed_services: { id: string; name: string; provider: string | null; contract_status: string | null; provenance: string | null }[];
  public_information: PublicStatement[];
  commercial_signals: CommercialSignal[];
  reviews: { id: string; state: string; created_at: string }[];
  collection: { enabled: boolean; observations: number; mature_observations: number };
}

export const LEVEL_LABELS: Record<TrackingLevel, string> = {
  CRITICAL: 'Critique', HIGH: 'Élevé', MEDIUM: 'À surveiller', LOW: 'Stable', UNKNOWN: 'À établir',
};
export const STAGE_LABELS: Record<string, string> = {
  LEAD: 'À qualifier', MQL: 'Besoin identifié', SAL: 'Pris en charge', SQL: 'Qualifié', OPPORTUNITY: 'Opportunité',
  PROPOSAL: 'Proposition validée', WON: 'Gagné', LOST: 'Perdu',
};
export const renewalLabel = (days: number | null) => days === null ? 'Non renseignée'
  : days < 0 ? `Dépassée de ${-days} j` : days === 0 ? 'Aujourd’hui' : `Dans ${days} j`;
export const frenchDate = (value: string) => new Date(value).toLocaleDateString('fr-FR');
