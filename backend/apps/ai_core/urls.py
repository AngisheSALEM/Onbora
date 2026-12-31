from django.urls import path
from .services.core_workspace_views import CorePortfolioView,CoreAccountWorkspaceView
from .services.field_review_views import FieldReviewCreateView,FieldReviewDetailView,FieldReviewValidationView,FieldReviewRebaseView
from .services.account_render_views import AccountRenderView,AccountRenderPdfView
from .services.commercial_decision_views import AccountQualificationView, QualificationDecisionView, ProposalApprovalView
from .vector_search.canonical_views import CanonicalSearchView
from .dossier.views import DossierDetailView, DossierDecisionView, DossierComparisonView
from .company_analysis.views import CompanyResearchCreateView, CompanyResearchDetailView
from .views import (
    AIHealthView,
    AICatalogSearchView,
    AICatalogServiceDetailView,
    AIPreCallView,
    AIPostCallView,
    AILeadScoringView,
    AIChurnRadarView,
    AISalesEnrichmentView,
    AIAnalyzeConversationView,
    AIValidateActionView,
    AISessionDetailView,
    AIToolsListView,
    AIAudioTranscribeView,
    AIVectorSearchView,
    AIEnterpriseSimilarView,
    AIMarketIntelDiscoverView,
    AIDiscoveryJobDetailView,
    AIVectorReindexView,
)

urlpatterns = [
    path('workspace/',CorePortfolioView.as_view(),name='core_workspace'),
    path('workspace/<int:enterprise_id>/',CoreAccountWorkspaceView.as_view(),name='core_account_workspace'),
    path('dossiers/<int:enterprise_id>/field-reviews/',FieldReviewCreateView.as_view()),
    path('field-reviews/<uuid:review_id>/',FieldReviewDetailView.as_view()),
    path('field-reviews/<uuid:review_id>/validate/',FieldReviewValidationView.as_view()),
    path('field-reviews/<uuid:review_id>/rebase/',FieldReviewRebaseView.as_view()),
    path('dossiers/<int:enterprise_id>/render/',AccountRenderView.as_view(),name='account_render'),
    path('dossiers/<int:enterprise_id>/render.pdf',AccountRenderPdfView.as_view(),name='account_render_pdf'),
    path('dossiers/<int:enterprise_id>/qualification/',AccountQualificationView.as_view(),name='account_qualification'),
    path('qualification-decisions/<uuid:decision_id>/',QualificationDecisionView.as_view(),name='qualification_decision'),
    path('qualification-decisions/<uuid:decision_id>/approve/',ProposalApprovalView.as_view(),name='proposal_approval'),
    path('dossiers/<int:enterprise_id>/search/', CanonicalSearchView.as_view(), name='dossier_search'),
    path('dossiers/<int:enterprise_id>/', DossierDetailView.as_view(), name='dossier_detail'),
    path('dossiers/<int:enterprise_id>/comparison/', DossierComparisonView.as_view(), name='dossier_comparison'),
    path('dossiers/<int:enterprise_id>/versions/<int:version>/', DossierDetailView.as_view(), name='dossier_version'),
    path('decisions/<uuid:decision_id>/', DossierDecisionView.as_view(), name='dossier_decision'),
    path("research/enterprises/<int:enterprise_id>/", CompanyResearchCreateView.as_view(), name="company_research_create"),
    path("research/jobs/<uuid:job_id>/", CompanyResearchDetailView.as_view(), name="company_research_detail"),
    # Santé et métadonnées
    path("health/", AIHealthView.as_view(), name="health"),
    path("tools/", AIToolsListView.as_view(), name="tools_list"),

    # RAG Catalogue Orange Business
    path("catalog/search/", AICatalogSearchView.as_view(), name="catalog_search"),
    path("catalog/service/<str:service_id>/", AICatalogServiceDetailView.as_view(), name="catalog_service_detail"),

    # Transcription audio via Gemini (STT unifié)
    path("transcribe/", AIAudioTranscribeView.as_view(), name="audio_transcribe"),

    # 5 Moteurs d'action B2B
    path("pre-call/", AIPreCallView.as_view(), name="pre_call"),
    path("post-call/", AIPostCallView.as_view(), name="post_call"),
    path("lead-scoring/", AILeadScoringView.as_view(), name="lead_scoring"),
    path("churn-radar/", AIChurnRadarView.as_view(), name="churn_radar"),
    path("sales-enrichment/", AISalesEnrichmentView.as_view(), name="sales_enrichment"),

    # Session & Human-in-the-Loop
    path("analyze/", AIAnalyzeConversationView.as_view(), name="analyze"),
    path("validate/", AIValidateActionView.as_view(), name="validate"),
    path("session/<str:session_id>/", AISessionDetailView.as_view(), name="session_detail"),

    # Recherche vectorielle semantique et veille marche
    path("vector/search/", AIVectorSearchView.as_view(), name="vector_search"),
    path("vector/similar-enterprises/", AIEnterpriseSimilarView.as_view(), name="vector_similar"),
    path("vector/market-intel/discover/", AIMarketIntelDiscoverView.as_view(), name="market_intel_discover"),
    path("vector/market-intel/jobs/<uuid:job_id>/", AIDiscoveryJobDetailView.as_view(), name="discovery_job"),
    path("vector/reindex/", AIVectorReindexView.as_view(), name="vector_reindex"),
]
