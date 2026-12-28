import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from discovery.models import ClientConversation

class ProspectDossier(models.Model):
    INBOUND_CONVERSATION = 'INBOUND_CONVERSATION'
    OUTBOUND_VISIT = 'OUTBOUND_VISIT'
    
    SOURCE_CHOICES = [
        (INBOUND_CONVERSATION, 'Conversation en ligne'),
        (OUTBOUND_VISIT, 'Visite commerciale terrain'),
    ]
    
    DRAFT = 'DRAFT'
    QUALIFYING = 'QUALIFYING'
    NEW = 'NEW'
    DISPATCHED = 'DISPATCHED'
    IN_REVIEW = 'IN_REVIEW'
    ESTIMATE_PREPARED = 'ESTIMATE_PREPARED'
    NEGOTIATION = 'NEGOTIATION'
    ACCEPTED = 'ACCEPTED'
    PROVISIONING = 'PROVISIONING'
    COMPLETED = 'COMPLETED'
    TRAINING = 'TRAINING'
    REJECTED = 'REJECTED'
    
    STATUS_CHOICES = [
        (DRAFT, 'Brouillon'),
        (QUALIFYING, 'conversation en cours'),
        (NEW, 'Nouveau / Qualifié'),
        (DISPATCHED, 'Affecté au KAM'),
        (IN_REVIEW, 'En revue'),
        (ESTIMATE_PREPARED, 'Proposition commerciale rédigée'),
        (NEGOTIATION, 'En négociation'),
        (ACCEPTED, 'Signé / Accepté'),
        (PROVISIONING, 'Provisioning technique'),
        (COMPLETED, 'Installé / Opérationnel'),
        (TRAINING, 'En cours d\'adoption / Formation'),
        (REJECTED, 'Rejeté / Perdu'),
    ]
    
    source = models.CharField(
        max_length=30,
        choices=SOURCE_CHOICES,
        default=INBOUND_CONVERSATION
    )
    conversation = models.ForeignKey(
        ClientConversation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dossiers'
    )
    visit_report = models.ForeignKey(
        'sales.VisitReport',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dossiers'
    )
    kam = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'KAM'},
        related_name='assigned_dossiers'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=NEW
    )
    contact_name = models.CharField(max_length=150, blank=True, default='')
    phone = models.CharField(max_length=50, blank=True, default='')
    rccm = models.CharField(max_length=100, blank=True, default='', help_text="Numéro d'immatriculation RCCM")
    billing_address = models.TextField(blank=True, default='', help_text="Adresse complète de facturation")
    is_complete = models.BooleanField(default=False, help_text="Indique si le dossier contractuel est complet")
    raw_conversation_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Consolidation des données de conversation (besoins, contraintes, outils actuels)"
    )
    internal_kam_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        source_name = "Inbound" if self.source == self.INBOUND_CONVERSATION else "Outbound"
        return f"Dossier #{self.id} ({source_name} - {self.get_status_display()})"


class KamAppointment(models.Model):
    VISIT_PURPOSES = [
        ('DISCOVERY', 'Prospection / Découverte'),
        ('QUALIFICATION', 'Qualification / Proposition'),
        ('FOLLOW_UP', 'Suivi / Revue client'),
        ('GROWTH', 'Renouvellement / Développement'),
    ]
    PURPOSE_SOURCES = [
        ('AUTO', 'Suggestion automatique'),
        ('MANUAL', 'Choix du KAM'),
    ]
    MEETING_TYPES = [
        ('PHYSICAL', 'Visite Terrain (Physique)'),
        ('GOOGLE_MEET', 'Google Meet / Visioconférence'),
        ('CALL', 'Appel Téléphonique'),
    ]
    STATUS_CHOICES = [
        ('SCHEDULED', 'Planifié'),
        ('IN_PROGRESS', 'En cours'),
        ('COMPLETED', 'Effectué / Rapport généré'),
        ('CANCELLED', 'Annulé'),
    ]

    kam = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='kam_appointments'
    )
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='kam_appointments'
    )
    title = models.CharField(max_length=200)
    meeting_type = models.CharField(max_length=20, choices=MEETING_TYPES, default='PHYSICAL')
    scheduled_at = models.DateTimeField()
    duration_minutes = models.IntegerField(default=45)
    location = models.CharField(max_length=255, blank=True, default='')
    meet_url = models.URLField(blank=True, default='')
    contact_name = models.CharField(max_length=150, blank=True, default='')
    contact_role = models.CharField(max_length=100, blank=True, default='')
    objective = models.TextField(blank=True, default='')
    visit_purpose = models.CharField(max_length=20, choices=VISIT_PURPOSES, null=True, blank=True)
    purpose_source = models.CharField(max_length=10, choices=PURPOSE_SOURCES, null=True, blank=True)
    purpose_reason = models.CharField(max_length=255, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return f"{self.title} - {self.enterprise.name} ({self.scheduled_at.strftime('%d/%m/%Y %H:%M')})"


class KamVisitReport(models.Model):
    appointment = models.OneToOneField(
        KamAppointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='report'
    )
    kam = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='kam_visit_reports'
    )
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='kam_visit_reports'
    )
    raw_transcript = models.TextField(blank=True, default='')
    audio_file_path = models.CharField(max_length=255, blank=True, default='')
    executive_summary = models.TextField(blank=True, default='')
    confirmed_needs = models.JSONField(default=list, blank=True)
    objections_raised = models.JSONField(default=list, blank=True)
    actions_todo = models.JSONField(default=list, blank=True)
    follow_up_email_draft = models.TextField(blank=True, default='')
    bant_scores = models.JSONField(default=dict, blank=True)
    conversion_status = models.CharField(max_length=30, default='IN_NEGOTIATION')
    crm_sync_status = models.CharField(
        max_length=30,
        choices=[
            ('PENDING', 'En attente'),
            ('SYNCED_DYNAMICS', 'Synchronisé Dynamics 365'),
            ('FAILED', 'Erreur de synchronisation'),
        ],
        default='PENDING'
    )
    crm_payload = models.JSONField(default=dict, blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Rapport KAM: {self.enterprise.name} ({self.created_at.strftime('%d/%m/%Y')})"


class AccountCommercialAction(models.Model):
    """Action planned or performed on an account, with an attributable outcome."""
    TYPES = [
        ('CALL', 'Appel'), ('EMAIL', 'Email'), ('FOLLOW_UP', 'Relance'),
        ('PROPOSAL', 'Proposition commerciale'), ('VISIT', 'Visite en présentiel'),
        ('OTHER', 'Autre action'),
    ]
    STATUSES = [('SCHEDULED', 'Programmée'), ('COMPLETED', 'Réalisée'), ('CANCELLED', 'Annulée')]

    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE, related_name='commercial_actions')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='created_commercial_actions')
    completed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='completed_commercial_actions')
    appointment = models.OneToOneField(KamAppointment, null=True, blank=True, on_delete=models.SET_NULL, related_name='commercial_action')
    action_type = models.CharField(max_length=20, choices=TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    contact_name = models.CharField(max_length=150, blank=True, default='')
    location = models.CharField(max_length=255, blank=True, default='')
    scheduled_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUSES, default='SCHEDULED')
    completed_at = models.DateTimeField(null=True, blank=True)
    result = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_at', 'id']
        indexes = [models.Index(fields=['enterprise', 'status', 'scheduled_at'], name='kam_action_account_status_idx')]


class PreCallBriefing(models.Model):
    kam = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pre_call_briefings'
    )
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='pre_call_briefings'
    )
    company_overview = models.JSONField(default=dict, blank=True)
    key_decision_makers = models.JSONField(default=list, blank=True)
    detected_business_challenges = models.JSONField(default=list, blank=True)
    custom_pitch_angles = models.JSONField(default=list, blank=True)
    critical_discovery_questions = models.JSONField(default=list, blank=True)
    golden_rules = models.JSONField(default=list, blank=True)
    analysis_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Briefing Pre-Call: {self.enterprise.name} ({self.kam.username})"


class RelationshipCoverage(models.Model):
    """
    Cartographie relationnelle des décideurs et parties prenantes d'un compte PME ou Grand Compte.
    Permet au KAM de piloter le multi-threading et de détecter le risque de mono-champion.
    """
    ROLE_CLASSIFICATION_CHOICES = [
        ('ECONOMIC_BUYER', 'Acheteur Économique (DG, DAF, Propriétaire)'),
        ('TECH_DECIDER', 'Décideur Technique (DSI, Responsable IT)'),
        ('CHAMPION', 'Champion Interne (Sponsor pro-MSP)'),
        ('DETRACTOR', 'Détracteur / Bloqueur (Soutien concurrent)'),
        ('END_USER', 'Utilisateur Final / Métier'),
        ('GATEKEEPER', 'Contrôleur d\'accès / Secrétaire général'),
    ]
    INFLUENCE_LEVEL_CHOICES = [
        ('HIGH', 'Influence Majeure / Décisionnaire direct'),
        ('MEDIUM', 'Influence Forte / Prescripteur'),
        ('LOW', 'Influence Faible / Consultatif'),
    ]
    COVERAGE_STATUS_CHOICES = [
        ('COVERED', 'Couvert (Relation active prouvée < 60j)'),
        ('SINGLE_POINT_OF_FAILURE', 'Point Unique de Défaillance (Mono-champion)'),
        ('MISSING', 'Identifié mais non rencontré / Non couvert'),
        ('UNKNOWN', 'Rôle non identifié dans l\'entreprise'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='relationship_coverages',
        help_text="Entreprise (PME ou Grand Compte) pilotée par le KAM"
    )
    contact_name = models.CharField(max_length=150, help_text="Nom complet de l'interlocuteur")
    contact_role = models.CharField(max_length=100, help_text="Titre officiel dans l'entreprise (ex: DAF, DSI)")
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=50, blank=True, default='')
    role_classification = models.CharField(
        max_length=30,
        choices=ROLE_CLASSIFICATION_CHOICES,
        default='CHAMPION',
        db_index=True
    )
    influence_level = models.CharField(
        max_length=10,
        choices=INFLUENCE_LEVEL_CHOICES,
        default='MEDIUM'
    )
    coverage_status = models.CharField(
        max_length=30,
        choices=COVERAGE_STATUS_CHOICES,
        default='MISSING',
        db_index=True
    )
    is_mono_champion_risk = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Vrai si l'opportunité dépend exclusivement de ce seul contact"
    )
    last_interaction_at = models.DateTimeField(null=True, blank=True, help_text="Date de la dernière interaction prouvée")
    last_interaction_proof = models.ForeignKey(
        'sales.Evidence',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contact_interactions',
        help_text="Preuve formelle de la dernière interaction"
    )
    notes = models.TextField(blank=True, default='', help_text="Notes de posture, attentes et motivations")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['enterprise', '-influence_level', 'contact_name']
        verbose_name = "Couverture Relationnelle"
        verbose_name_plural = "Couvertures Relationnelles"

    def __str__(self):
        return f"{self.contact_name} ({self.get_role_classification_display()}) - {self.enterprise.name}"


class SyncOperation(models.Model):
    """
    Outbox transactionnelle PostgreSQL pour la synchronisation asynchrone et résiliente
    vers Microsoft Dynamics 365 Dataverse (Epic 4).
    Garantit zéro écriture CRM directe bloquante dans le cycle de requête HTTP.
    """
    TARGET_SYSTEM_CHOICES = [
        ('DYNAMICS_365', 'Microsoft Dynamics 365 Dataverse'),
        ('KAABU', 'CRM Kaabu Orange'),
    ]
    ENTITY_TYPE_CHOICES = [
        ('ACCOUNT', 'Compte Entreprise (account)'),
        ('APPOINTMENT', 'Rendez-vous / Compte-rendu (appointment)'),
        ('CONTACT', 'Contact / Partie prenante (contact)'),
        ('OPPORTUNITY', 'Opportunité B2B (opportunity)'),
    ]
    OPERATION_CHOICES = [
        ('CREATE', 'Création'),
        ('UPDATE', 'Mise à jour'),
        ('UPSERT', 'Création ou Mise à jour'),
    ]
    STATUS_CHOICES = [
        ('PENDING', 'En attente de traitement par le worker'),
        ('PROCESSING', 'En cours d\'exécution'),
        ('SUCCEEDED', 'Synchronisé avec succès dans Dynamics'),
        ('FAILED', 'Échec définitif après réessais'),
        ('CONFLICT', 'Conflit de version OData nécessitant arbitrage'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target_system = models.CharField(max_length=30, choices=TARGET_SYSTEM_CHOICES, default='DYNAMICS_365', db_index=True)
    entity_type = models.CharField(max_length=30, choices=ENTITY_TYPE_CHOICES, db_index=True)
    entity_id = models.CharField(max_length=100, db_index=True, help_text="ID interne de l'entité Onbora")
    operation = models.CharField(max_length=20, choices=OPERATION_CHOICES, default='UPSERT')
    payload = models.JSONField(default=dict, help_text="Schéma formaté pour l'API Dataverse OData v9.2")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', db_index=True)
    retry_count = models.IntegerField(default=0)
    max_retries = models.IntegerField(default=5)
    last_error = models.TextField(blank=True, default='')
    remote_id = models.CharField(max_length=150, blank=True, default='', help_text="GUID distant Dataverse retourné")
    scheduled_at = models.DateTimeField(default=timezone.now, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_at']
        verbose_name = "Opération de Synchronisation Outbox"
        verbose_name_plural = "Opérations de Synchronisation Outbox"

    def __str__(self):
        return f"Sync [{self.target_system}] {self.entity_type} #{self.entity_id} -> {self.status} (Essai {self.retry_count}/{self.max_retries})"


class AccountMemoryEvent(models.Model):
    """
    Registre immuable de la mémoire de compte (Epic 5).
    Consigne les décisions stratégiques, promesses commerciales, litiges SLA et jalons
    pour garantir la continuité de compte et alimenter le dossier de passation (Handover).
    """
    EVENT_TYPES = [
        ('DECISION', 'Décision Stratégique Validée'),
        ('PROMISE', 'Promesse Commerciale / Engagement FAI'),
        ('INCIDENT', 'Incident Majeur / Litige SLA'),
        ('MILESTONE', 'Jalon Contractuel / Avenant'),
        ('ORGANIZATION_CHANGE', 'Changement dans l\'Organigramme Client'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='memory_events',
        help_text="Compte concerné par l'événement de mémoire"
    )
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES, db_index=True)
    summary = models.CharField(max_length=255, help_text="Titre concis de l'événement")
    details = models.TextField(help_text="Description factuelle, engagements et contexte")
    occurred_at = models.DateTimeField(db_index=True, help_text="Date réelle à laquelle l'événement s'est produit")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logged_account_events',
        help_text="KAM ou manager ayant consigné l'événement"
    )
    evidence = models.ForeignKey(
        'sales.Evidence',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='memory_events',
        help_text="Preuve formelle associée (rapport, email, observation)"
    )
    is_critical = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Drapeau d'attention prioritaire lors de la passation de compte"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-occurred_at', '-created_at']
        verbose_name = "Événement Mémoire de Compte"
        verbose_name_plural = "Événements Mémoire de Compte"

    def __str__(self):
        return f"[{self.get_event_type_display()}] {self.enterprise.name} : {self.summary}"


class ChurnRadarAssessment(models.Model):
    """
    Diagnostic du Radar de Churn & Upsell par Compte Entreprise.
    Fondé sur un moteur de règles déterministe (health_score 0-100) enrichi par Core AI
    pour l'explicabilité, les plans de rétention et le catalogue Orange Business.
    """
    RISK_LEVELS = [
        ('UNKNOWN', 'À évaluer'),
        ('LOW', 'Sain'),
        ('MEDIUM', 'Sous surveillance'),
        ('HIGH', 'À risque élevé'),
        ('CRITICAL', 'Critique'),
    ]

    PRIORITY_LEVELS = [
        ('P1', 'Priorité 1 - Immédiate'),
        ('P2', 'Priorité 2 - Sous 48h'),
        ('P3', 'Priorité 3 - Suivi normal'),
    ]

    TREND_CHOICES = [
        ('UP', 'En amélioration'),
        ('DOWN', 'En dégradation'),
        ('STABLE', 'Stable'),
    ]

    enterprise = models.OneToOneField(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='churn_assessment',
        help_text="Entreprise auditée par le Radar de Churn"
    )
    health_score = models.IntegerField(
        default=None, null=True, blank=True,
        help_text="Score de santé déterministe de 0 à 100 (>=70: Sain, 40-69: Surveillance, <40: Risque élevé)"
    )
    churn_risk_score = models.IntegerField(
        default=None, null=True, blank=True,
        help_text="Risque de churn (100 - health_score)"
    )
    risk_level = models.CharField(
        max_length=20,
        choices=RISK_LEVELS,
        default='UNKNOWN',
        db_index=True
    )
    priority_level = models.CharField(
        max_length=10,
        choices=PRIORITY_LEVELS,
        default='P3'
    )
    trend = models.CharField(
        max_length=10,
        choices=TREND_CHOICES,
        default='STABLE'
    )
    risk_reasons = models.JSONField(
        default=list,
        blank=True,
        help_text="Liste des signaux factuels motivant le score"
    )
    retention_plan = models.JSONField(
        default=dict,
        blank=True,
        help_text="Plan d'action de rétention (urgence, action concrète, email de conciliation)"
    )
    upsell_opportunities = models.JSONField(
        default=list,
        blank=True,
        help_text="Opportunités d'expansion identifiées sur le catalogue Orange Business B2B"
    )
    days_without_action = models.IntegerField(
        default=None, null=True, blank=True,
        help_text="Jours écoulés sans interaction KAM ni RDV"
    )
    is_renewal_imminent = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True si le contrat arrive à échéance dans <= 90 jours"
    )
    renewal_days = models.IntegerField(
        null=True,
        blank=True,
        help_text="Jours restants avant l'échéance contractuelle"
    )
    last_action_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date de la dernière interaction prouvée"
    )
    next_action_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date du prochain rendez-vous planifié"
    )
    ai_scored_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Horodatage de la dernière analyse par Core AI"
    )
    rules_version = models.CharField(
        max_length=20,
        default='v1.0',
        help_text="Version des règles métier appliquées"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['health_score', '-updated_at']
        verbose_name = "Évaluation Radar Churn"
        verbose_name_plural = "Évaluations Radar Churn"

    def __str__(self):
        return f"{self.enterprise.name} - Santé: {self.health_score}/100 ({self.get_risk_level_display()})"


class ChurnRadarSnapshot(models.Model):
    """
    Photographie historique temporelle de la santé de compte pour alimenter les graphiques (7j, 30j, 90j).
    """
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.CASCADE,
        related_name='churn_snapshots'
    )
    health_score = models.IntegerField()
    churn_risk_score = models.IntegerField()
    risk_level = models.CharField(max_length=20)
    calculated_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-calculated_at']
        verbose_name = "Instantané Radar Churn"
        verbose_name_plural = "Instantanés Radar Churn"

    def __str__(self):
        return f"Snapshot {self.enterprise.name} @ {self.calculated_at.strftime('%Y-%m-%d')} ({self.health_score}/100)"


class B2BNewsFeedItem(models.Model):
    """
    Fil d'actualité et de veille stratégique B2B pour les Key Account Managers (KAM).
    Consigne deux types de signaux majeurs :
    1. Nouvelles économiques, opérationnelles et organisationnelles sur les comptes B2B en portefeuille.
    2. Nouveaux comptes et opportunités B2B découverts sur le net (Web Sourcing, réseaux pro, annonces).
    """
    CATEGORY_CHOICES = [
        ('UNKNOWN', 'À qualifier'),
        ('EXPANSION', 'Croissance & Expansion'),
        ('MANAGEMENT', 'Gouvernance & DSI'),
        ('TECH_PROJECT', 'Projet Tech & Télécoms'),
        ('INCIDENT', 'Incident & Insatisfaction Concurrent'),
        ('FINANCE', 'Financement & Levée de Fonds'),
        ('NEW_ACCOUNT', 'Nouveau Compte Détecté'),
    ]

    PRIORITY_CHOICES = [
        ('HIGH', 'Haute priorité (Action sous 24h)'),
        ('MEDIUM', 'Moyenne priorité (Opportunité active)'),
        ('NORMAL', 'Veille normale (Information continue)'),
    ]

    SIGNAL_STRENGTH_CHOICES = [
        ('STRONG', 'Signal fort'),
        ('WEAK', 'Signal faible'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey(
        'sales.Enterprise',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='b2b_news_items',
        help_text="Entreprise B2B en portefeuille (optionnel si nouveau compte détecté sur le net)"
    )
    is_web_discovery = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True si nouveau compte détecté sur le web, False si compte portefeuille B2B"
    )

    # Métadonnées de sourcing pour les nouveaux comptes trouvés sur le net
    discovered_company_name = models.CharField(max_length=150, blank=True, default='', help_text="Nom de la nouvelle entreprise détectée sur le web")
    discovered_website = models.URLField(blank=True, default='', help_text="Site web ou domaine de l'entreprise")
    discovered_sector = models.CharField(max_length=100, blank=True, default='', help_text="Secteur d'activité identifié")
    discovered_location = models.CharField(max_length=150, blank=True, default='', help_text="Ville / Région détectée (ex: Kinshasa - Gombe, Lubumbashi)")
    discovered_size = models.CharField(max_length=50, blank=True, default='', help_text="Taille estimée (ex: 20-50 salariés, PME)")
    discovered_signals = models.JSONField(default=list, blank=True, help_text="Signaux web détectés (stack tech, recrutement, etc.)")

    lead_offer_analysis = models.JSONField(default=dict, blank=True)
    company_photo_url = models.URLField(max_length=2048, blank=True, default='')
    company_photo_source_url = models.URLField(max_length=2048, blank=True, default='')
    photo_checked_at = models.DateTimeField(null=True, blank=True, db_index=True)
    photo_changed_at = models.DateTimeField(null=True, blank=True, db_index=True)

    # Contenu de l'actualité
    title = models.CharField(max_length=255, help_text="Titre accrocheur du signal d'actualité")
    summary = models.TextField(help_text="Synthèse factuelle de l'actualité")
    source_name = models.CharField(max_length=100, default='Presse Économique', help_text="Origine de l'information (ex: Presse Économique, LinkedIn Pro, Registre RCCM)")
    source_url = models.URLField(blank=True, default='', help_text="Lien direct vers la publication ou l'article")
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='UNKNOWN', db_index=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='MEDIUM', db_index=True)
    signal_strength = models.CharField(max_length=20, choices=SIGNAL_STRENGTH_CHOICES, default='WEAK', db_index=True, help_text="Intensité du signal pour déclencher une opportunité commerciale")
    signal_score = models.IntegerField(default=0, help_text="Score d'opportunité commerciale calculé par Core AI (0-100)")
    signal_rationale = models.CharField(max_length=255, blank=True, default='', help_text="Motivation synthétique Core AI pour le déclenchement de l'opportunité commerciale")

    # Analyse d'impact commercial & Recommandation Onbora Core AI
    commercial_angle = models.TextField(blank=True, default='', help_text="Opportunité commerciale et raison de contacter le compte")
    recommended_action = models.CharField(max_length=255, blank=True, default='', help_text="Action recommandée pour le KAM (ex: Proposer une liaison SD-WAN inter-sites)")
    recommended_offer = models.CharField(max_length=150, blank=True, default='', help_text="Offre Orange Business B2B recommandée")

    # Statuts de lecture et d'action du KAM
    is_read = models.BooleanField(default=False, db_index=True)
    is_saved = models.BooleanField(default=False, db_index=True)
    is_converted_to_portfolio = models.BooleanField(default=False, db_index=True, help_text="True si le nouveau compte a été ajouté au portefeuille du KAM")

    published_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-published_at', '-created_at']
        verbose_name = "Actualité B2B & Veille Web"
        verbose_name_plural = "Actualités B2B & Veille Web"

    def __str__(self):
        target = self.enterprise.name if self.enterprise else self.discovered_company_name
        tag = "Web" if self.is_web_discovery else "Portefeuille"
        return f"[{tag}] {target} : {self.title}"


class SectorOfferEvent(models.Model):
    class Kind(models.TextChoices):
        VIEWED = 'VIEWED', 'Consultée'
        PROPOSED = 'PROPOSED', 'Proposée'
        DECLINED = 'DECLINED', 'Refusée après proposition'
        UPSELL = 'UPSELL', 'Montée en gamme acceptée'

    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    service = models.ForeignKey('catalog.ServiceCatalog', on_delete=models.CASCADE)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    day = models.DateField(db_index=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=['enterprise', 'service', 'kind', 'day'], name='kam_sector_offer_event_daily')]


class InboundCampaign(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=120)
    intro = models.CharField(max_length=600)
    published = models.BooleanField(default=False)


class InboundDiagnostic(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(InboundCampaign, related_name='diagnostics', on_delete=models.CASCADE)
    feed_item = models.OneToOneField(B2BNewsFeedItem, related_name='inbound_diagnostic',
                                    null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    answers = models.JSONField()
    company = models.CharField(max_length=100, blank=True)
    person = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    requested_at = models.DateTimeField(null=True)
    qualified_at = models.DateTimeField(null=True)


class KamDisplayPriority(models.Model):
    """User-specific ordering of existing accounts and leads; grants no access."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='kam_display_priorities')
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE,
                                   related_name='kam_display_priorities')
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ['position', 'pk']
        constraints = [models.UniqueConstraint(fields=['user', 'enterprise'], name='unique_kam_display_priority')]


class KamFeedVisit(models.Model):
    class Scope(models.TextChoices):
        LEADS = 'leads', 'Nouveaux leads'
        PORTFOLIO = 'portfolio', 'Actualité portefeuille'
        NOTIFICATIONS = 'notifications', 'Notifications'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    scope = models.CharField(max_length=16, choices=Scope.choices)
    visited_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'scope'], name='unique_kam_feed_visit_scope')]


class LeadImageSearchBudget(models.Model):
    """Serialise les reservations du quota des recherches d images."""


class AnalysisSignalRun(models.Model):
    """A retained research observation, including runs that yielded no supported facts."""
    origin_job_id = models.UUIDField(unique=True)
    job = models.OneToOneField('ai_core.CompanyResearchJob', null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='signal_run')
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE)
    sector = models.CharField(max_length=100, blank=True)
    observed_at = models.DateTimeField(db_index=True)
    recorded_at = models.DateTimeField(default=timezone.now)
    outcome = models.CharField(max_length=40, blank=True)


class AnalysisSignal(models.Model):
    """One distinct attributable fact per enterprise; repeated research is not a new signal."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enterprise = models.ForeignKey('sales.Enterprise', on_delete=models.CASCADE, related_name='analysis_signals')
    fingerprint = models.CharField(max_length=64)
    title = models.TextField()
    category = models.CharField(max_length=30, db_index=True)
    sector = models.CharField(max_length=100, blank=True)
    first_seen = models.DateTimeField(db_index=True)
    last_seen = models.DateTimeField()
    event_date = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['enterprise', 'fingerprint'], name='unique_analysis_signal_fact')]


class AnalysisSignalObservation(models.Model):
    """Immutable sourced version of a signal in a particular research run."""
    signal = models.ForeignKey(AnalysisSignal, on_delete=models.CASCADE, related_name='observations')
    run = models.ForeignKey(AnalysisSignalRun, on_delete=models.CASCADE, related_name='observations')
    observed_at = models.DateTimeField(db_index=True)
    confidence = models.CharField(max_length=30)
    payload = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['signal', 'run'], name='unique_signal_run_observation')]


class AnalysisSignalReview(models.Model):
    STATES = [('NEW', 'À examiner'), ('VERIFY', 'À vérifier'), ('ACTIONED', 'Action engagée'),
              ('CLOSED', 'Clôturé'), ('DISMISSED', 'Écarté')]
    PRIORITIES = [('UNKNOWN', 'À qualifier'), ('HIGH', 'Haute'), ('MEDIUM', 'Moyenne'), ('NORMAL', 'Veille')]
    signal = models.ForeignKey(AnalysisSignal, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    state = models.CharField(max_length=20, choices=STATES, default='NEW')
    priority = models.CharField(max_length=20, choices=PRIORITIES, default='UNKNOWN')
    note = models.TextField(blank=True)
    actioned_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['signal', 'user'], name='unique_signal_user_review')]


class AnalysisSignalReviewEvent(models.Model):
    signal = models.ForeignKey(AnalysisSignal, on_delete=models.CASCADE, related_name='review_events')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    state = models.CharField(max_length=20)
    priority = models.CharField(max_length=20)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)





