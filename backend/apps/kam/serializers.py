from rest_framework import serializers
from .models import ProspectDossier, RelationshipCoverage
from accounts.serializers import UserSerializer
from twin.models import BusinessTwin

class BusinessTwinSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessTwin
        fields = ['id', 'current_state', 'proposed_state', 'recommended_services', 'roadmap', 'created_at']

class ProspectDossierSerializer(serializers.ModelSerializer):
    kam_details = UserSerializer(source='kam', read_only=True)
    company_name = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()
    details_summary = serializers.SerializerMethodField()
    has_twin = serializers.SerializerMethodField()
    recommendations = serializers.SerializerMethodField()

    class Meta:
        model = ProspectDossier
        fields = [
            'id', 'source', 'conversation', 'visit_report', 'kam', 'kam_details',
            'status', 'raw_conversation_data', 'internal_kam_notes',
            'company_name', 'contact_name', 'email', 'phone', 'rccm', 
            'billing_address', 'is_complete', 'details_summary',
            'has_twin', 'recommendations', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'source', 'conversation', 'visit_report', 'created_at', 'updated_at']

    def get_company_name(self, obj):
        if obj.source == ProspectDossier.INBOUND_CONVERSATION and obj.conversation:
            profile = obj.conversation.extracted_profile or {}
            client = obj.conversation.client
            return profile.get('company_name') or (client.company_name if client else None) or "Entreprise Inconnue (Inbound)"
        elif obj.source == ProspectDossier.OUTBOUND_VISIT and obj.visit_report:
            return obj.visit_report.preparation.enterprise.name
        return "Entreprise Inconnue"

    def get_email(self, obj):
        if obj.source == ProspectDossier.INBOUND_CONVERSATION and obj.conversation and obj.conversation.client:
            return obj.conversation.client.email
        return None

    def get_details_summary(self, obj):
        if obj.source == ProspectDossier.INBOUND_CONVERSATION and obj.conversation:
            profile = obj.conversation.extracted_profile or {}
            problems = profile.get('current_problems', [])
            return f"Besoins qualifiés : {', '.join(problems)}" if problems else "Aucun problème spécifique qualifié."
        elif obj.source == ProspectDossier.OUTBOUND_VISIT and obj.visit_report:
            return obj.visit_report.executive_summary
        return ""

    def get_has_twin(self, obj):
        return hasattr(obj, 'business_twin')

    def get_recommendations(self, obj):
        try:
            return obj.business_twin.recommended_services
        except:
            return []

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Fallback for contact_name if empty
        if not data.get('contact_name'):
            if instance.source == ProspectDossier.INBOUND_CONVERSATION and instance.conversation:
                client = instance.conversation.client
                if client:
                    data['contact_name'] = f"{client.first_name} {client.last_name}".strip() or client.username
                else:
                    data['contact_name'] = "Visiteur Anonyme"
            elif instance.source == ProspectDossier.OUTBOUND_VISIT and instance.visit_report:
                prep = instance.visit_report.preparation
                data['contact_name'] = f"Commercial: {prep.salesperson.first_name} {prep.salesperson.last_name}".strip() or prep.salesperson.username
            else:
                data['contact_name'] = "Contact Inconnu"
                
        # Fallback for phone if empty
        if not data.get('phone'):
            if instance.source == ProspectDossier.INBOUND_CONVERSATION and instance.conversation:
                profile = instance.conversation.extracted_profile or {}
                client = instance.conversation.client
                data['phone'] = profile.get('phone') or (client.phone if client else None)
        return data


class RelationshipCoverageSerializer(serializers.ModelSerializer):
    enterprise_name = serializers.ReadOnlyField(source='enterprise.name')
    role_classification_display = serializers.CharField(source='get_role_classification_display', read_only=True)
    influence_level_display = serializers.CharField(source='get_influence_level_display', read_only=True)
    coverage_status_display = serializers.CharField(source='get_coverage_status_display', read_only=True)

    class Meta:
        model = RelationshipCoverage
        fields = [
            'id', 'enterprise', 'enterprise_name', 'contact_name', 'contact_role',
            'contact_email', 'contact_phone', 'role_classification',
            'role_classification_display', 'influence_level', 'influence_level_display',
            'coverage_status', 'coverage_status_display', 'is_mono_champion_risk',
            'last_interaction_at', 'last_interaction_proof', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


from .models import AccountMemoryEvent

class AccountMemoryEventSerializer(serializers.ModelSerializer):
    enterprise_name = serializers.ReadOnlyField(source='enterprise.name')
    created_by_name = serializers.ReadOnlyField(source='created_by.username')
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)

    class Meta:
        model = AccountMemoryEvent
        fields = [
            'id', 'enterprise', 'enterprise_name', 'event_type', 'event_type_display',
            'summary', 'details', 'occurred_at', 'created_by', 'created_by_name',
            'evidence', 'is_critical', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


from .models import B2BNewsFeedItem

class B2BNewsFeedItemSerializer(serializers.ModelSerializer):
    contacts = serializers.SerializerMethodField()
    lead_offer_names = serializers.SerializerMethodField()
    lead_qualification_status = serializers.SerializerMethodField()
    company_photo_url = serializers.ReadOnlyField()
    company_photo_source_url = serializers.ReadOnlyField()
    account_origin = serializers.SerializerMethodField()
    is_profile_entry = serializers.SerializerMethodField()
    lead_basis = serializers.SerializerMethodField()
    display_title = serializers.SerializerMethodField()

    def get_lead_qualification_status(self, obj):
        from kam.services.lead_qualification import lead_qualification_status
        return lead_qualification_status(obj)

    def get_lead_offer_names(self, obj):
        return [offer["name"] for offer in obj.lead_offer_analysis.get("offers", [])]

    def get_contacts(self, obj):
        from kam.services.lead_contacts import lead_contacts
        return lead_contacts(obj.enterprise)

    def get_lead_basis(self, obj):
        if obj.source_name == 'Campagne inbound':
            return 'Demande entrante'
        if self.get_is_profile_entry(obj):
            from kam.services.imported_accounts import lead_information
            return lead_information(obj.enterprise, obj.enterprise.seed_import.payload)['basis']
        if obj.is_web_discovery and (obj.category == 'NEW_ACCOUNT' or self._is_listing_title(obj.title)):
            return 'Entreprise repérée'
        return 'Signal repéré'

    def get_display_title(self, obj):
        if obj.is_web_discovery and self._is_listing_title(obj.title):
            return obj.discovered_sector or getattr(obj.enterprise, 'sector', '') or 'Activité à qualifier'
        return obj.title

    @staticmethod
    def _is_listing_title(title):
        _, _, descriptor = title.partition(' — ')
        descriptor = descriptor.casefold().replace('’', "'")
        return descriptor.startswith(('opportunité b2b (', "opportunité d'acquisition b2b ("))

    def get_account_origin(self, obj):
        from sales.services.account_origin import account_origin
        return account_origin(obj.enterprise)

    def get_is_profile_entry(self, obj):
        from kam.services.imported_accounts import import_entry_id
        imported = getattr(obj.enterprise, 'seed_import', None) if obj.enterprise else None
        return bool(imported and obj.pk == import_entry_id(imported.external_id))

    enterprise_name = serializers.ReadOnlyField(source='enterprise.name')
    enterprise_sector = serializers.ReadOnlyField(source='enterprise.sector')
    enterprise_location = serializers.ReadOnlyField(source='enterprise.location')
    enterprise_website = serializers.ReadOnlyField(source='enterprise.website')
    enterprise_assigned_kam = serializers.ReadOnlyField(source='enterprise.assigned_kam.username')
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    signal_strength_display = serializers.CharField(source='get_signal_strength_display', read_only=True)

    class Meta:
        model = B2BNewsFeedItem
        fields = [
            'id', 'enterprise', 'enterprise_name', 'enterprise_sector', 'enterprise_location', 'enterprise_website',
            'account_origin', 'is_profile_entry', 'lead_basis', 'display_title',
            'enterprise_assigned_kam', 'is_web_discovery',
            'discovered_company_name', 'discovered_website', 'discovered_sector',
            'discovered_location', 'discovered_size', 'discovered_signals',
            'company_photo_url', 'company_photo_source_url', 'contacts', 'lead_offer_names',
            'lead_qualification_status',
            'title', 'summary', 'source_name', 'source_url',
            'category', 'category_display', 'priority', 'priority_display',
            'signal_strength', 'signal_strength_display', 'signal_score', 'signal_rationale',
            'commercial_angle', 'recommended_action', 'recommended_offer',
            'is_read', 'is_saved', 'is_converted_to_portfolio',
            'published_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']



