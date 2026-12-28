export type GrowthStage = 'UNKNOWN' | 'STARTUP' | 'SCALING' | 'MATURE' | 'RESTRUCTURING' | 'CONGLOMERATE';
export type ClientStatus = 'UNKNOWN' | 'NON_CLIENT' | 'PARTIAL_CLIENT' | 'MULTI_PRODUCT_CLIENT' | 'CHURN_RISK';
export type SlaStatus = 'HEALTHY' | 'WARNING' | 'BREACHED';
export type CommitmentStatus = 'PENDING' | 'IN_PROGRESS' | 'OVERDUE' | 'DONE';
export type DecisionRole = 'UNKNOWN' | 'ECONOMIC_BUYER' | 'CHAMPION' | 'TECHNICAL_BUYER' | 'USER' | 'INFLUENCER' | 'GATEKEEPER' | 'BLOCKER';
export type InfluenceLevel = 'UNKNOWN' | 'HIGH' | 'MEDIUM' | 'LOW';
export type StanceTowardsOrange = 'POSITIVE' | 'NEUTRAL' | 'NEGATIVE' | 'UNKNOWN';
export type SignalCategory = 'EXECUTIVE_MOVE' | 'EXPANSION' | 'FUNDING_M_AND_A' | 'RFP_TENDER' | 'HIRING_SPIKE' | 'REGULATORY';

export interface ActiveContract {
  service_name: string;
  end_date: string;
  is_renewal_imminent: boolean;
  sla_status: SlaStatus;
  monthly_value?: number;
}

export interface OpenCommitment {
  id: string;
  action: string;
  owner: string;
  due_date: string;
  status: CommitmentStatus;
}

export interface Stakeholder {
  id: string;
  full_name: string;
  job_title: string;
  role_in_decision: DecisionRole;
  influence_level: InfluenceLevel;
  stance_towards_orange: StanceTowardsOrange;
  last_contacted_date: string | null;
  last_contacted_by: string | null;
  key_notes: string;
  avatar_url?: string;
}

export interface TriggerSignal {
  id: string;
  category: SignalCategory;
  title: string;
  description: string;
  source: string;
  date: string;
  is_urgent?: boolean;
}

export interface PainHypothesis {
  hypothesis: string;
  trigger_evidence: string;
  discovery_angle: string;
}

export interface OrangeOpportunity {
  solution_category: string;
  value_proposition: string;
  potential_mrr: number | null;
}

export interface VisitStrategy {
  primary_objective: string;
  ideal_outcome: string;
  suggested_agenda: string[];
  traps_to_avoid: string[];
}

export interface KamVisitBriefingData {
  account_id: string;
  account_name: string;
  industry: string;
  growth_stage: GrowthStage;
  firmographics: {
    headcount: number | null;
    estimated_annual_revenue: string;
    locations_count: number | null;
    countries: string[];
    business_model_summary: string;
  };
  orange_relationship: {
    client_status: ClientStatus;
    wallet_share_percentage: number | null;
    mrr_current: number | null;
    total_telecom_cloud_budget: number | null;
    active_contracts: ActiveContract[];
    recent_incidents_count_30d: number | null;
    critical_incidents_summary: string;
    last_interactions_summary: string[];
    open_commitments: OpenCommitment[];
  };
  stakeholders_mapping: Stakeholder[];
  missing_stakeholders_alert: string[];
  trigger_signals: TriggerSignal[];
  technical_environment: {
    current_competitors: string[];
    installed_cloud_telecom_stack: string[];
    known_constraints: string[];
    cybersecurity_compliance_needs: string[];
  };
  ai_hypotheses_and_playbook: {
    pain_hypotheses: PainHypothesis[];
    orange_opportunities: OrangeOpportunity[];
  };
  visit_strategy: VisitStrategy;
}

export interface AccountOrigin {
  code: 'CRM' | 'ANALYSIS' | 'ONBORA' | 'WEB';
  label: string;
}

export interface StrategicVisit {
  account_origin?: AccountOrigin;
  id: string;
  account_id: string;
  account_name: string;
  contact_name?: string;
  contact_role?: string;
  contact_phone?: string;
  contact_email?: string;
  current_operator?: string;
  current_connectivity?: string;
  orange_contract_end_date?: string;
  growth_project?: string;
  meeting_title: string;
  meeting_time: string;
  meeting_date: string; // YYYY-MM-DD
  duration_minutes: number;
  location: string;
  dot_color: 'blue' | 'green' | 'orange' | 'red';
  status_label: string;
  is_prepared: boolean;
  preparation_time_minutes: number;
  golden_rule: string;
  briefing: KamVisitBriefingData;
  debrief_completed?: boolean;
  crm_id?: string;
  conversion_status?: 'PROSPECT' | 'IN_NEGOTIATION' | 'CONVERTED' | 'LOST';
  converted_amount?: number;
  converted_offer?: string;
  conversion_notes?: string;
  assigned_at?: string;
  is_recently_added?: boolean;
  is_web_converted?: boolean;
}

export interface MeetingDebrief {
  visit_id: string;
  account_name: string;
  date: string;
  audio_duration_seconds: number;
  transcript_text: string;
  executive_summary: string;
  confirmed_needs?: string[];
  objections_raised?: string[];
  recommended_packages?: {
    id?: string;
    title: string;
    price_range: string;
    description: string;
    match_reason: string;
  }[];
  client_followup_email: {
    subject: string;
    body: string;
  };
  commitments_extracted: OpenCommitment[];
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH';
  next_step_recommendation: string;
}

export type KamLeadContact = { kind: 'phone' | 'email'; value: string; source_url: string };

export type KamLeadQualification = 'qualified' | 'incomplete' | 'to_qualify';

export interface B2BNewsItem {
  account_origin?: AccountOrigin;
  is_profile_entry?: boolean;
  lead_basis?: string;
  display_title?: string;
  company_photo_url?: string;
  contacts?: KamLeadContact[];
  lead_offer_names?: string[];
  lead_qualification_status?: KamLeadQualification | null;
  id: string;
  enterprise?: number | null;
  enterprise_name?: string;
  enterprise_sector?: string;
  enterprise_location?: string;
  enterprise_website?: string;
  enterprise_assigned_kam?: string;
  is_web_discovery: boolean;
  discovered_company_name: string;
  discovered_website: string;
  discovered_sector: string;
  discovered_location: string;
  discovered_size: string;
  discovered_signals: string[];
  title: string;
  summary: string;
  source_name: string;
  source_url: string;
  category: 'EXPANSION' | 'MANAGEMENT' | 'TECH_PROJECT' | 'INCIDENT' | 'FINANCE' | 'NEW_ACCOUNT';
  category_display: string;
  priority: 'HIGH' | 'MEDIUM' | 'NORMAL';
  priority_display: string;
  signal_strength?: 'STRONG' | 'WEAK';
  signal_strength_display?: string;
  signal_score?: number;
  signal_rationale?: string;
  commercial_angle: string;
  recommended_action: string;
  recommended_offer: string;
  is_read: boolean;
  is_saved: boolean;
  is_converted_to_portfolio: boolean;
  published_at: string;
  created_at: string;
  updated_at: string;
}

