from django.urls import path
from apps.ai_core.services.rollout_views import RolloutAvailabilityView, PilotFeedbackView
from .intelligence_views import (IntelligenceSectorView, IntelligenceComparisonView, IntelligenceRadarView,
    IntelligencePortfolioView, IntelligenceWatchView, IntelligenceWatchRetryView)
from .account_activity_views import AccountActivityView, AccountActionDetailView
from .meeting_report_views import MeetingReportView, MeetingReportDocumentView
from .sector_analytics_views import SectorAnalyticsView
from .inbound_views import (
    KamInboundCampaignView, KamInboundQualificationView, PublicInboundCampaignView, PublicInboundVisitView,
)
from .views import (
    DossierListView, DossierDetailView, DossierBusinessTwinView, 
    DossierExportView, DossierProvisionView, DossierHandoverPackView,
    KamStrategicAccountListView, KamBriefingDetailView, KamAccountDebriefView,
    KamAccountUpdateInfoView,
    KamAppointmentListCreateView, KamAppointmentDetailView, KamAppointmentPurposeSuggestionView,
    KamAppointmentPreparationView, KamCompleteVocalMeetingView,
    KamVisitHistoryListView, KamVisitReportDetailView, KamAudioTranscribeView,
    RelationshipCoverageListCreateView, RelationshipCoverageDetailView, RelationshipCoverageDiagnosticView,
    AccountMemoryEventListCreateView, AccountHandoverPackView, AccountRiskSignalsView,
)
from .installed_offer_views import KamInstalledOffersView, KamInstalledOfferDetailView
from .commercial_intelligence_views import (
    PreCallBriefingDetailView, PreCallBriefingListView,
    TechnicalSpecsDetailView, TechnicalSpecsPdfView,
    PostCallExecutionDetailView, PostCallSyncCrmView,
    LeadScoringListView, ChurnRadarView
)
from .churn_views import (
    PortfolioSummaryView,
    ChurnRadarRiskAccountsView,
    ChurnRadarRenewalsAccountsView,
    ChurnRadarUpsellAccountsView,
    ChurnRadarNoActionAccountsView,
    AccountRadarDetailView,
    ChurnRadarRecalculateView
)
from .comparison_views import (
    KamSectorOverviewView,
    KamEnterpriseComparisonView,
)
from .commercial_action_views import B2BNewsCommercialActionView
from .services.news_feed_views import (
    B2BFeedNavigationView,
    B2BNewsFeedListView,
    B2BNewsFeedReadToggleView,
    B2BNewsFeedSaveToggleView,
    B2BNewsFeedConvertView,
    B2BNewsFeedRefreshView,
    B2BEnterpriseNewsView,
    B2BNewsFeedMarkAllReadView,
)


urlpatterns = [
    path('intelligence/availability/', RolloutAvailabilityView.as_view()),
    path('intelligence/feedback/', PilotFeedbackView.as_view()),
    path('intelligence/sector/', IntelligenceSectorView.as_view()),
    path('intelligence/comparison/', IntelligenceComparisonView.as_view()),
    path('intelligence/radar/<int:enterprise_id>/', IntelligenceRadarView.as_view()),
    path('intelligence/portfolio/', IntelligencePortfolioView.as_view()),
    path('intelligence/watch/', IntelligenceWatchView.as_view()),
    path('intelligence/watch/<int:enterprise_id>/retry/', IntelligenceWatchRetryView.as_view()),
    path('sector-analytics/', SectorAnalyticsView.as_view(), name='kam-sector-analytics'),
    path('inbound/', KamInboundCampaignView.as_view()),
    path('inbound/leads/<uuid:diagnostic_id>/', KamInboundQualificationView.as_view()),
    path('inbound/public/<uuid:slug>/', PublicInboundCampaignView.as_view()),
    path('inbound/public/<uuid:slug>/visit/', PublicInboundVisitView.as_view()),
    path('accounts/<int:account_id>/activity/', AccountActivityView.as_view(), name='kam-account-activity'),
    path('accounts/<int:account_id>/actions/<int:action_id>/', AccountActionDetailView.as_view(), name='kam-account-action-detail'),
    path('accounts/<int:account_id>/report-draft/', MeetingReportView.as_view(), name='kam-account-report-draft'),
    path('accounts/<int:account_id>/report-complete/', MeetingReportView.as_view(operation='complete'), name='kam-account-report-complete'),
    path('accounts/<int:account_id>/report-document/', MeetingReportDocumentView.as_view(), name='kam-account-report-document'),
    path('appointments/<int:pk>/report-draft/', MeetingReportView.as_view(), name='kam-appointment-report-draft'),
    path('appointments/<int:pk>/report-complete/', MeetingReportView.as_view(operation='complete'), name='kam-appointment-report-complete'),
    path('appointments/<int:pk>/report-document/', MeetingReportDocumentView.as_view(), name='kam-appointment-report-document'),
    # Comparateur Sectoriel & Benchmarking B2B ("Versus" style)
    path('comparisons/sectors/', KamSectorOverviewView.as_view(), name='kam-comparisons-sectors'),
    path('comparisons/', KamEnterpriseComparisonView.as_view(), name='kam-comparisons-detail'),

    # Radar Churn & Pilotage Portefeuille (Architecture Décisionnelle Déterministe + Core AI)
    path('portfolio-summary/', PortfolioSummaryView.as_view(), name='kam-portfolio-summary'),
    path('churn-radar/risk/', ChurnRadarRiskAccountsView.as_view(), name='kam-churn-radar-risk'),
    path('churn-radar/renewals/', ChurnRadarRenewalsAccountsView.as_view(), name='kam-churn-radar-renewals'),
    path('churn-radar/upsell/', ChurnRadarUpsellAccountsView.as_view(), name='kam-churn-radar-upsell'),
    path('churn-radar/no-action/', ChurnRadarNoActionAccountsView.as_view(), name='kam-churn-radar-no-action'),
    path('churn-radar/recalculate/', ChurnRadarRecalculateView.as_view(), name='kam-churn-radar-recalculate'),
    path('accounts/<int:enterprise_id>/radar/', AccountRadarDetailView.as_view(), name='kam-account-radar-detail'),
    path('accounts/<int:enterprise_id>/news/', B2BEnterpriseNewsView.as_view(), name='kam-account-news-list'),

    # 1. Pre-Call Intelligence (Briefing pré-RDV en 2 minutes) & Fiche Technique
    path('pre-call/<int:account_id>/', PreCallBriefingDetailView.as_view(), name='kam-pre-call-detail'),
    path('pre-call/<int:account_id>/technical-specs/', TechnicalSpecsDetailView.as_view(), name='kam-technical-specs-detail'),
    path('pre-call/<int:account_id>/technical-specs/pdf/', TechnicalSpecsPdfView.as_view(), name='kam-technical-specs-pdf'),
    path('pre-call/list/', PreCallBriefingListView.as_view(), name='kam-pre-call-list'),

    # 2. Post-Call Execution (Email prêt à envoyer & Synchronisation CRM Dynamics)
    path('post-call/<int:report_id>/', PostCallExecutionDetailView.as_view(), name='kam-post-call-detail'),
    path('visits/<int:report_id>/sync-crm/', PostCallSyncCrmView.as_view(), name='kam-visit-sync-crm'),

    # 3. Lead Scoring B2B (Priorisation du pipeline)
    path('lead-scoring/', LeadScoringListView.as_view(), name='kam-lead-scoring'),

    # 4. Radar Churn & Upsell (Détection proactive)
    path('churn-radar/', ChurnRadarView.as_view(), name='kam-churn-radar'),

    # Comptes & Visites existantes
    path('accounts/', KamStrategicAccountListView.as_view(), name='kam-accounts-list'),
    path('accounts/<int:account_id>/debrief/', KamAccountDebriefView.as_view(), name='kam-account-debrief'),
    path('accounts/<int:account_id>/update-info/', KamAccountUpdateInfoView.as_view(), name='kam-account-update-info'),
    path('accounts/<int:account_id>/installed-offers/', KamInstalledOffersView.as_view(), name='kam-account-installed-offers'),
    path('accounts/<int:account_id>/installed-offers/<int:offer_id>/', KamInstalledOfferDetailView.as_view(), name='kam-account-installed-offer-detail'),
    path('briefing/<int:account_id>/', KamBriefingDetailView.as_view(), name='kam-briefing-detail'),
    
    # Agenda, Rendez-vous & Clôture vocale connectée à Core AI
    path('transcribe/', KamAudioTranscribeView.as_view(), name='kam-transcribe'),
    path('appointments/', KamAppointmentListCreateView.as_view(), name='kam-appointments-list-create'),
    path('appointments/purpose-suggestion/', KamAppointmentPurposeSuggestionView.as_view(), name='kam-appointment-purpose-suggestion'),
    path('appointments/<int:pk>/preparation/', KamAppointmentPreparationView.as_view(), name='kam-appointment-preparation'),
    path('appointments/<int:pk>/', KamAppointmentDetailView.as_view(), name='kam-appointment-detail'),
    path('appointments/<int:pk>/complete-vocal/', KamCompleteVocalMeetingView.as_view(), name='kam-appointment-complete-vocal'),

    # Historique réel des visites et rapports exécutifs
    path('visits/', KamVisitHistoryListView.as_view(), name='kam-visits-history'),
    path('visits/<int:pk>/', KamVisitReportDetailView.as_view(), name='kam-visit-detail'),

    path('dossiers/', DossierListView.as_view(), name='dossier-list'),
    path('dossiers/<int:pk>/', DossierDetailView.as_view(), name='dossier-detail'),
    path('dossiers/<int:pk>/business-twin/', DossierBusinessTwinView.as_view(), name='dossier-business-twin'),
    path('dossiers/<int:pk>/export/', DossierExportView.as_view(), name='dossier-export'),
    path('dossiers/<int:pk>/provision/', DossierProvisionView.as_view(), name='dossier-provision'),
    path('dossiers/<int:pk>/handover-pack/', DossierHandoverPackView.as_view(), name='dossier-handover-pack'),

    # 5. Cartographie Relationnelle & Détection Mono-Champion (Epic 1)
    path('relationships/', RelationshipCoverageListCreateView.as_view(), name='kam-relationships-list-create'),
    path('relationships/<uuid:pk>/', RelationshipCoverageDetailView.as_view(), name='kam-relationships-detail'),
    path('relationships/diagnostic/<int:enterprise_id>/', RelationshipCoverageDiagnosticView.as_view(), name='kam-relationships-diagnostic'),

    # 6. Mémoire de Compte & Radar de Risque Explicable (Epic 5)
    path('accounts/<int:enterprise_id>/memory/', AccountMemoryEventListCreateView.as_view(), name='account-memory-list-create'),
    path('accounts/<int:enterprise_id>/handover-pack/', AccountHandoverPackView.as_view(), name='account-handover-pack'),
    path('accounts/<int:enterprise_id>/risk-signals/', AccountRiskSignalsView.as_view(), name='account-risk-signals'),

    # 7. Fil d'actualité B2B & Veille Web Sourcing
    path('feed/', B2BNewsFeedListView.as_view(), name='kam-feed-list'),
    path('feed/navigation/', B2BFeedNavigationView.as_view(), name='kam-feed-navigation'),
    path('feed/<uuid:pk>/commercial-action/', B2BNewsCommercialActionView.as_view(), name='kam-feed-commercial-action'),
    path('feed/<uuid:pk>/company-sheet/', B2BNewsCommercialActionView.as_view(export_pdf=True), name='kam-feed-company-sheet'),
    path('feed/refresh/', B2BNewsFeedRefreshView.as_view(), name='kam-feed-refresh'),
    path('feed/mark-all-read/', B2BNewsFeedMarkAllReadView.as_view(), name='kam-feed-mark-all-read'),
    path('feed/<uuid:pk>/read/', B2BNewsFeedReadToggleView.as_view(), name='kam-feed-read-toggle'),
    path('feed/<uuid:pk>/save/', B2BNewsFeedSaveToggleView.as_view(), name='kam-feed-save-toggle'),
    path('feed/<uuid:pk>/convert/', B2BNewsFeedConvertView.as_view(), name='kam-feed-convert'),
]




