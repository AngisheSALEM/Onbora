import logging
import re
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime
from django.utils import timezone
from django.db import transaction
from django.db.models import Case, Count, Q, When
from sales.models import Enterprise, Plaque
from kam.models import B2BNewsFeedItem, KamFeedVisit
from kam.services.lead_qualification import lead_qualification_status, with_lead_qualification
from kam.services.display_priority import prioritize_queryset
from ai_core.services.commercial_signal_scorer import commercial_signal_scorer
from rest_framework.exceptions import PermissionDenied

logger = logging.getLogger(__name__)


def local_feed_scope(user):
    location = (getattr(user, "location", "") or "").strip()
    return re.split(r"[,/()]|\s+[-–—]\s+", location, maxsplit=1)[0].strip()


def kam_feed_visibility(user):
    owned_campaign = Q(inbound_diagnostic__campaign__owner=user)
    usual_scope = Q(enterprise__assigned_kam=user) | Q(
        is_web_discovery=True, enterprise__assigned_kam__isnull=True)
    return (usual_scope & Q(inbound_diagnostic__isnull=True)) | owned_campaign


class B2BNewsFeedService:
    """
    Service de veille stratégique et fil d'actualité B2B pour les Key Account Managers (KAM).
    Gère la restitution des signaux sur le portefeuille et les nouveaux comptes détectés sur le net.
    Intègre le scoring Core AI pour qualifier chaque actualité en Signal Fort ou Signal Faible.
    """

    @staticmethod
    def visible_feed(user=None):
        qs = B2BNewsFeedItem.objects.select_related(
            'enterprise', 'enterprise__assigned_kam', 'enterprise__seed_import').exclude(
                # Imported identities are discovery leads, not portfolio news.
                is_web_discovery=False, category='NEW_ACCOUNT', signal_score=0,
                enterprise__seed_import__isnull=False)
        from sales.services.data_policy import operational_enterprises
        qs = qs.filter(Q(enterprise__isnull=True) | Q(enterprise__in=operational_enterprises()))
        if user is not None and user.role == 'KAM':
            qs = qs.filter(kam_feed_visibility(user))
        return with_lead_qualification(qs)

    @classmethod
    def navigation_counts(cls, user):
        scopes = KamFeedVisit.Scope
        visits = dict(KamFeedVisit.objects.filter(user=user).values_list('scope', 'visited_at'))
        filters = {
            scopes.LEADS: Q(is_web_discovery=True),
            scopes.PORTFOLIO: Q(is_web_discovery=False),
            scopes.NOTIFICATIONS: Q(signal_strength='STRONG'),
        }
        for scope, visited_at in visits.items():
            filters[scope] &= Q(created_at__gt=visited_at)
        return cls.visible_feed(user).aggregate(**{
            scope: Count('pk', filter=condition) for scope, condition in filters.items()
        })

    @staticmethod
    def record_navigation_visit(user, scope):
        visited_at = timezone.now()
        visit, created = KamFeedVisit.objects.get_or_create(
            user=user, scope=scope, defaults={'visited_at': visited_at},
        )
        if not created:
            KamFeedVisit.objects.filter(pk=visit.pk, visited_at__lt=visited_at).update(visited_at=visited_at)

    @classmethod
    def get_feed(
        cls,
        user,
        feed_type: str = 'ALL',
        category: Optional[str] = None,
        search: Optional[str] = None,
        enterprise_id: Optional[Any] = None,
        is_saved: Optional[bool] = None,
        signal_strength: Optional[str] = None,
        limit: int = 50,
        origin: Optional[str] = None,
        page: int = 1,
        local_only: bool = False,
        qualification: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Récupère le fil d'actualité filtré et agrégé pour le KAM connecté.
        Permet de filtrer par type (Tous, Nouveaux leads, Portefeuille) et par intensité de signal (Fort, Faible).
        Utilise select_related pour garantir zéro requête N+1.
        """
        qs = cls.visible_feed(user)
        if origin == 'ANALYSIS':
            qs = qs.filter(enterprise__seed_import__payload__kind='lead')
        elif origin == 'CRM':
            qs = qs.filter(Q(enterprise__crm_record__isnull=False) | (
                Q(enterprise__crm_id__isnull=False) & ~Q(enterprise__crm_id=''))).exclude(
                    enterprise__seed_import__payload__kind='lead')
        elif origin == 'ONBORA':
            qs = qs.filter(enterprise__isnull=False, enterprise__seed_import__isnull=True,
                           enterprise__crm_record__isnull=True).filter(
                               Q(enterprise__crm_id__isnull=True) | Q(enterprise__crm_id=''))
        elif origin == 'WEB':
            qs = qs.filter(enterprise__isnull=True)

        # Filtrage par entreprise spécifique si demandé
        if enterprise_id:
            clean_eid = str(enterprise_id).replace('account-', '').strip()
            if clean_eid.isdigit():
                eid_int = int(clean_eid)
                qs = qs.filter(enterprise_id=eid_int)

        location = local_feed_scope(user)
        if local_only and location:
            pattern = rf"\b{re.escape(location)}\b"
            account_location = Q(enterprise__location__iregex=pattern)
            missing_account_location = Q(enterprise__location__isnull=True) | Q(enterprise__location="")
            account_location |= missing_account_location & Q(enterprise__city__iexact=location)
            qs = qs.filter(Q(discovered_location__iregex=pattern) | (Q(discovered_location="") & account_location))

        base_qs = qs
        # Filtrage par type de fil (Nouveaux leads / Portefeuille / Tous)
        if feed_type == 'PORTFOLIO':
            qs = qs.filter(is_web_discovery=False)
        elif feed_type == 'WEB_DISCOVERY':
            qs = qs.filter(is_web_discovery=True)
            incoming = Case(When(inbound_diagnostic__isnull=False, then=0), default=1)
            without_photo = Case(When(company_photo_url='', then=1), default=0)
            qs = qs.order_by(incoming, without_photo, '-published_at', '-created_at', 'pk')

        # Filtre par intensité de signal (Signaux forts / Signaux faibles)
        if signal_strength and signal_strength.upper() in ('STRONG', 'WEAK'):
            qs = qs.filter(signal_strength=signal_strength.upper())

        # Filtre catégorie
        if category and category != 'ALL':
            qs = qs.filter(category=category)

        # Filtre favoris
        if is_saved is not None:
            qs = qs.filter(is_saved=is_saved)

        # Filtre recherche textuelle
        if search:
            s = search.strip()
            qs = qs.filter(
                Q(title__icontains=s) |
                Q(summary__icontains=s) |
                Q(commercial_angle__icontains=s) |
                Q(signal_rationale__icontains=s) |
                Q(discovered_company_name__icontains=s) |
                Q(enterprise__name__icontains=s) |
                Q(discovered_sector__icontains=s) |
                Q(discovered_location__icontains=s)
            )

        if feed_type != 'WEB_DISCOVERY':
            qs = qs.order_by('-published_at', '-created_at', 'pk')

        qs = prioritize_queryset(qs, user, enterprise_field='enterprise_id')

        matching_ids = None
        if qualification:
            matching_ids = [item.pk for item in qs.filter(is_web_discovery=True).iterator(chunk_size=150)
                            if lead_qualification_status(item) == qualification]

        total_count = qs.count() if matching_ids is None else len(matching_ids)
        page_count = max(1, (total_count + limit - 1) // limit)
        page = min(max(1, page), page_count)
        offset = (page - 1) * limit
        items = (list(qs[offset:offset + limit]) if matching_ids is None else
                 list(qs.filter(pk__in=matching_ids[offset:offset + limit])))

        # Métriques globales rapides

        counters = base_qs.aggregate(
            all=Count('pk'),
            portfolio=Count('pk', filter=Q(is_web_discovery=False)),
            web_discovery=Count('pk', filter=Q(is_web_discovery=True)),
            unread=Count('pk', filter=Q(is_read=False)),
            saved=Count('pk', filter=Q(is_saved=True)),
            strong_signals=Count('pk', filter=Q(signal_strength='STRONG')),
            weak_signals=Count('pk', filter=Q(signal_strength='WEAK')),
        )
        return {
            "items": items, "total_count": total_count, "counters": counters,
            "page": page, "page_count": page_count, "location": location,
        }


    @classmethod
    def get_enterprise_feed(
        cls,
        enterprise_id: Any,
        user=None,
        category: Optional[str] = None,
        is_saved: Optional[bool] = None,
        signal_strength: Optional[str] = None,
        search: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Retourne spécifiquement le fil d'actualité et de signaux pour une entreprise B2B donnée.
        """
        clean_eid = str(enterprise_id).replace('account-', '').strip()
        if not clean_eid.isdigit():
            return {
                "items": [],
                "total_count": 0,
                "counters": {"all": 0, "unread": 0, "saved": 0, "strong_signals": 0, "weak_signals": 0}
            }

        eid_int = int(clean_eid)

        qs = cls.visible_feed(user).filter(enterprise_id=eid_int)

        if category and category != 'ALL':
            qs = qs.filter(category=category)
        if signal_strength and signal_strength.upper() in ('STRONG', 'WEAK'):
            qs = qs.filter(signal_strength=signal_strength.upper())
        if is_saved is not None:
            qs = qs.filter(is_saved=is_saved)
        if search:
            s = search.strip()
            qs = qs.filter(
                Q(title__icontains=s) |
                Q(summary__icontains=s) |
                Q(commercial_angle__icontains=s) |
                Q(signal_rationale__icontains=s)
            )

        total_count = qs.count()
        base_enterprise_qs = cls.visible_feed(user).filter(enterprise_id=eid_int)
        unread_count = base_enterprise_qs.filter(is_read=False).count()
        saved_count = base_enterprise_qs.filter(is_saved=True).count()
        strong_count = base_enterprise_qs.filter(signal_strength='STRONG').count()
        weak_count = base_enterprise_qs.filter(signal_strength='WEAK').count()
        items = list(qs.order_by('-published_at')[:30])

        return {
            "items": items,
            "total_count": total_count,
            "counters": {
                "all": base_enterprise_qs.count(),
                "unread": unread_count,
                "saved": saved_count,
                "strong_signals": strong_count,
                "weak_signals": weak_count,
            }
        }

    @classmethod
    def ensure_enterprise_news(cls, enterprise_id: int) -> List[B2BNewsFeedItem]:
        """Return persisted research news without manufacturing sector-based stories."""
        return list(B2BNewsFeedItem.objects.filter(enterprise_id=enterprise_id))

    @classmethod
    def mark_as_read(cls, item_id: str, is_read: bool = True, user=None) -> B2BNewsFeedItem:
        """Marque une actualité comme lue ou non-lue."""
        item = cls.visible_feed(user).get(id=item_id)
        item.is_read = is_read
        item.save(update_fields=['is_read', 'updated_at'])
        return item

    @classmethod
    def mark_all_as_read(cls, user=None) -> int:
        """Marque toutes les actualités non lues comme lues."""
        qs = cls.visible_feed(user).filter(is_read=False)
        count = qs.count()
        qs.update(is_read=True, updated_at=timezone.now())
        return count

    @classmethod
    def toggle_saved(cls, item_id: str, user=None) -> B2BNewsFeedItem:
        """Bascule l'état favori d'une actualité."""
        item = cls.visible_feed(user).get(id=item_id)
        item.is_saved = not item.is_saved
        item.save(update_fields=['is_saved', 'updated_at'])
        return item

    @classmethod
    @transaction.atomic
    def convert_to_portfolio_account(cls, item_id: str, user) -> Dict[str, Any]:
        """
        Convertit un nouveau compte découvert sur le net en compte d'entreprise B2B formel
        dans le portefeuille du KAM connecté et déclenche immédiatement les calculs du Core AI :
        1. Scoring de Churn Radar & Plan de rétention
        2. Benchmark & Comparaison Sectorielle ("Versus")
        3. Génération des signaux stratégiques dédiés
        """
        from kam.services.churn_radar_service import ChurnRadarService
        from kam.services.enterprise_comparison_service import EnterpriseComparisonService

        if user.role != 'KAM':
            raise PermissionDenied('Seul un KAM peut ajouter un lead à son portefeuille.')
        item = cls.visible_feed(user).get(id=item_id)
        
        if item.enterprise:
            # Si l'entreprise est déjà liée, on l'assigne au KAM s'il n'est pas déjà assigné
            enterprise = Enterprise.objects.select_for_update().get(pk=item.enterprise_id)
            if enterprise.assigned_kam_id and enterprise.assigned_kam_id != user.pk:
                raise PermissionDenied('Ce compte est déjà affecté à un autre KAM.')
            if not enterprise.assigned_kam:
                enterprise.assigned_kam = user
                enterprise.assigned_at = timezone.now()
                enterprise.assigned_entity = 'KAM_OFFICE'
                enterprise.save(update_fields=['assigned_kam', 'assigned_at', 'assigned_entity'])
            imported = getattr(enterprise, 'seed_import', None)
            if imported:
                from kam.services.imported_accounts import publish_imported_account
                publish_imported_account(imported, enterprise)
                return {
                    'enterprise_id': enterprise.pk, 'enterprise_name': enterprise.name,
                    'account_id': f'account-{enterprise.pk}',
                    'message': f'{enterprise.name} a été ajouté à votre portefeuille.',
                }
            item.is_converted_to_portfolio = True
            item.save(update_fields=['is_converted_to_portfolio', 'updated_at'])

            # Calculs Core AI immédiats
            try:
                assessment = ChurnRadarService.refresh_account_assessment(enterprise, use_ai=False)
            except Exception as e:
                logger.warning("Erreur calcul Churn Radar Core AI pour %s: %s", enterprise.id, e)
                assessment = None

            try:
                from .enterprise_comparison_service import comparison_scope
                with comparison_scope(user):
                    comp_data = EnterpriseComparisonService.compare(enterprise.id, None)
            except Exception as e:
                logger.warning("Erreur calcul comparatif Core AI pour %s: %s", enterprise.id, e)
                comp_data = {}

            return {
                "enterprise_id": enterprise.id,
                "enterprise_name": enterprise.name,
                "account_id": f"account-{enterprise.id}",
                "sector": enterprise.sector or "Services B2B",
                "health_score": getattr(assessment, 'health_score', 80),
                "risk_level": getattr(assessment, 'risk_level', 'LOW'),
                "overall_score": comp_data.get("overall_score_a", 60),
                "headline": comp_data.get("headline", ""),
                "message": f"Compte {enterprise.name} rattaché à votre portefeuille KAM et analysé par Core AI."
            }

        # Extraction des données clés
        company_name = item.discovered_company_name or item.title[:50]
        
        # Extraction du nombre de salariés
        size_str = item.discovered_size or "25 salariés"
        emp_match = re.search(r'(\d+)', size_str)
        employee_count = int(emp_match.group(1)) if emp_match else 25

        if 'fintech' in (item.discovered_sector or '').lower() or 'finance' in (item.discovered_sector or '').lower():
            estimated_revenue = 350000.00
        elif employee_count >= 100:
            estimated_revenue = 1200000.00
        elif employee_count >= 50:
            estimated_revenue = 600000.00
        else:
            estimated_revenue = 200000.00

        # Plaque par défaut
        plaque_obj = Plaque.objects.filter(is_active=True).first()
        plaque_code = plaque_obj.name if plaque_obj else 'Kinshasa (Gombe)'

        enterprise = Enterprise.objects.create(
            name=company_name,
            website=item.discovered_website or None,
            sector=item.discovered_sector or 'Tertiaire & Services',
            approximate_size=item.discovered_size or f"{employee_count} salariés",
            employee_count=employee_count,
            site_count=1,
            annual_revenue=estimated_revenue,
            location=item.discovered_location or 'Kinshasa',
            commune='Gombe' if 'gombe' in (item.discovered_location or '').lower() else 'Kinshasa',
            city='Kinshasa',
            plaque=plaque_code,
            plaque_rel=plaque_obj,
            segment='PME',
            assigned_entity='KAM_OFFICE',
            assigned_kam=user,
            assigned_at=timezone.now(),
            contact_name="Direction Générale",
            contact_role="Directeur Général & Fondateur",
            current_connectivity="",
            conversion_status='PROSPECT',
        )

        # Une découverte web ne fournit aucune preuve du parc installé.

        item.enterprise = enterprise
        item.is_converted_to_portfolio = True
        item.save(update_fields=['enterprise', 'is_converted_to_portfolio', 'updated_at'])

        logger.info("Nouveau compte web converti en portefeuille : %s (ID %s) par %s", enterprise.name, enterprise.id, user.username)

        # Core AI execution
        try:
            assessment = ChurnRadarService.refresh_account_assessment(enterprise, use_ai=False)
        except Exception as e:
            logger.warning("Erreur calcul Churn Radar Core AI pour %s: %s", enterprise.id, e)
            assessment = None

        try:
            from .enterprise_comparison_service import comparison_scope
            with comparison_scope(user):
                comp_data = EnterpriseComparisonService.compare(enterprise.id, None)
        except Exception as e:
            logger.warning("Erreur calcul comparatif Core AI pour %s: %s", enterprise.id, e)
            comp_data = {}

        try:
            cls.ensure_enterprise_news(enterprise.id)
        except Exception as e:
            logger.warning("Erreur génération actualités dédiées pour %s: %s", enterprise.id, e)

        return {
            "enterprise_id": enterprise.id,
            "enterprise_name": enterprise.name,
            "account_id": f"account-{enterprise.id}",
            "sector": enterprise.sector or "Fintech & Paiements Numériques",
            "health_score": getattr(assessment, 'health_score', 85),
            "risk_level": getattr(assessment, 'risk_level', 'LOW'),
            "overall_score": comp_data.get("overall_score_a", 60),
            "headline": comp_data.get("headline", ""),
            "message": f"Entreprise {enterprise.name} calculée par Core AI et intégrée à votre portefeuille avec succès."
        }

    @classmethod
    def seed_sample_news(cls, user=None) -> int:
        """Sample news is no longer provisioned into the application database."""
        return 0
