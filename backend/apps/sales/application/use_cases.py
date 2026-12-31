import logging
import os
import time
from typing import List, Dict, Any, Optional, Tuple
from django.db.models import Q, Count
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from datetime import datetime

logger = logging.getLogger(__name__)

from sales.models import Plaque, Enterprise, VisitPreparation, VisitReport, LiveVisitSession, ScraperCredential, VisitFormSubmission
from sales.domain.exceptions import (
    PlaqueNotFoundException,
    EnterpriseNotFoundException,
    VisitPreparationNotFoundException,
    LiveVisitSessionNotFoundException,
    VisitReportNotFoundException,
    ScraperCredentialNotFoundException,
)
from sales.application.dtos import (
    PlaqueDTO,
    PlaqueDetailDTO,
    EnterpriseDTO,
    EnterpriseMapDTO,
    EnterpriseBriefDTO,
    SalespersonActivityDTO,
    LiveCopilotTurnDTO,
    PostVisitReportResultDTO,
    CoreAIFeedbackDTO,
    VisitPreparationDTO,
    VisitReportDTO,
    VoiceUploadResultDTO,
    ScraperCredentialDTO,
)
from sales.infrastructure.core_ai_sales_client import CoreAISalesClient
from sales.infrastructure.scraper_service import CompanyScraperService
from kam.models import ProspectDossier
from twin.models import BusinessTwin
from catalog.models import ServiceCatalog
from reporting.utils import log_demo_event
from shared.application.use_case import BaseUseCase
from sales.services.qualification_service import BANTQualificationService
from sales.services.follow_up_service import FollowUpEmailService
from twin.services.roi_calculator_service import ROICalculatorService

class ListPlaquesUseCase(BaseUseCase[Any, List[PlaqueDTO]]):
    def execute(self, request: Any = None) -> List[PlaqueDTO]:
        plaques = Plaque.objects.filter(is_active=True).annotate(
            annotated_total_enterprises=Count('enterprises', distinct=True),
            annotated_ready_count=Count('enterprises', filter=Q(enterprises__is_ready_for_conversion=True), distinct=True)
        ).prefetch_related('assigned_salespersons')
        results = []
        for p in plaques:
            total_leads = getattr(p, 'annotated_total_enterprises', 0)
            ready_leads = getattr(p, 'annotated_ready_count', 0)
            salespersons = list(p.assigned_salespersons.all())
            assigned_ids = [u.id for u in salespersons]
            assigned_names = [f"{u.first_name} {u.last_name}".strip() or u.username for u in salespersons]
            results.append(PlaqueDTO(
                id=p.id,
                code=p.code,
                name=p.name,
                city=p.city,
                latitude=p.latitude,
                longitude=p.longitude,
                radius_km=p.radius_km,
                total_enterprises=total_leads,
                ready_count=ready_leads,
                assigned_salespersons=assigned_ids,
                assigned_salespersons_names=assigned_names,
                boundary_geojson=p.boundary_geojson or {},
                kml_data=p.kml_data,
                kml_url=f"/api/sales/plaques/{p.id}/kml/",
                is_active=p.is_active,
                center_latitude=p.latitude,
                center_longitude=p.longitude,
                created_at=getattr(p, 'created_at', None)
            ))
        return results


class GetPlaqueDetailUseCase(BaseUseCase[int, PlaqueDetailDTO]):
    def execute(self, plaque_id: int) -> PlaqueDetailDTO:
        try:
            plaque = Plaque.objects.prefetch_related('enterprises', 'assigned_salespersons').get(pk=plaque_id)
        except Plaque.DoesNotExist:
            raise PlaqueNotFoundException(plaque_id)

        leads_dto = []
        for e in plaque.enterprises.all():
            leads_dto.append(EnterpriseDTO(
                id=e.id,
                name=e.name,
                website=e.website,
                sector=e.sector,
                approximate_size=e.approximate_size,
                location=e.location,
                plaque=e.plaque,
                plaque_id=plaque.id,
                latitude=e.latitude,
                longitude=e.longitude,
                scraping_status=e.scraping_status,
                scraped_data=e.scraped_data,
                ai_hypotheses=e.ai_hypotheses,
                ai_tailored_pitch=e.ai_tailored_pitch,
                ai_key_questions=e.ai_key_questions,
                ai_potential_objections=e.ai_potential_objections,
                is_ready_for_conversion=e.is_ready_for_conversion,
                conversion_score=e.conversion_score,
                recommended_solution=e.recommended_solution,
                existing_crm_data=e.existing_crm_data,
                siren=e.siren,
                siret=e.siret,
                kaabu_organization_id=e.kaabu_organization_id,
                arrowsphere_tenant_id=e.arrowsphere_tenant_id,
                sync_status=e.sync_status,
                last_sync_date=e.last_sync_date
            ))

        assigned = [
            {"id": u.id, "username": u.username, "full_name": f"{u.first_name} {u.last_name}".strip() or u.username}
            for u in plaque.assigned_salespersons.all()
        ]

        return PlaqueDetailDTO(
            id=plaque.id,
            code=plaque.code,
            name=plaque.name,
            city=plaque.city,
            center_latitude=plaque.latitude,
            center_longitude=plaque.longitude,
            radius_km=plaque.radius_km,
            total_enterprises=len(leads_dto),
            ready_count=len([l for l in leads_dto if l.is_ready_for_conversion]),
            assigned_salespersons=assigned,
            leads=leads_dto
        )


class ScrapeAndEnrichEnterpriseUseCase(BaseUseCase[Tuple[int, Any], EnterpriseDTO]):
    """
    1. Récolte les données publiques (Site web + Réseaux sociaux).
    2. Envoie au microservice Core AI pour générer les hypothèses, le pitch et les objections.
    3. Met à jour la fiche entreprise et génère la fiche de préparation pré-visite.
    """
    def execute(self, params: Tuple[int, Any]) -> EnterpriseDTO:
        enterprise_id, user = params
        try:
            enterprise = Enterprise.objects.get(pk=enterprise_id)
        except Enterprise.DoesNotExist:
            raise EnterpriseNotFoundException(enterprise_id)

        # 1. Scraping
        scraper = CompanyScraperService()
        scraped_data = scraper.scrape_enterprise(
            enterprise_name=enterprise.name,
            website=enterprise.website,
            sector=enterprise.sector or "Services B2B"
        )
        enterprise.scraped_data = scraped_data
        enterprise.scraping_status = "SCRAPED"

        # 2. Appel Core AI pour génération d'hypothèses
        ai_client = CoreAISalesClient()
        ai_result = ai_client.generate_sales_hypotheses(
            company_name=enterprise.name,
            sector=enterprise.sector or "Services B2B",
            website=enterprise.website,
            scraped_data=scraped_data
        )

        enterprise.ai_hypotheses = ai_result.get("hypotheses", [])
        enterprise.ai_tailored_pitch = ai_result.get("tailored_pitch", "")
        enterprise.ai_key_questions = ai_result.get("key_questions", [])
        enterprise.ai_potential_objections = ai_result.get("potential_objections", [])
        enterprise.save()

        # 3. Synchronisation automatique avec la fiche VisitPreparation
        prep, _ = VisitPreparation.objects.get_or_create(
            enterprise=enterprise,
            defaults={
                "salesperson": user if (user and user.is_authenticated) else None,
                "meeting_objective": f"Présenter les solutions de connectivité Fibre et Cloud Orange B2B adaptées à {enterprise.name}",
                "hypothesis_to_verify": "\n".join(enterprise.ai_hypotheses),
                "custom_pitch": enterprise.ai_tailored_pitch,
                "key_questions": "\n".join(enterprise.ai_key_questions)
            }
        )
        if prep:
            prep.hypothesis_to_verify = "\n".join(enterprise.ai_hypotheses)
            prep.custom_pitch = enterprise.ai_tailored_pitch
            prep.key_questions = "\n".join(enterprise.ai_key_questions)
            prep.save()

        log_demo_event(
            'SCRAPING_ENRICHED',
            f"Fiche enrichie et hypothèses IA générées pour : {enterprise.name}",
            user=user if (user and user.is_authenticated) else None,
            metadata={"enterprise_id": enterprise.id, "provider": ai_result.get("provider")}
        )

        return EnterpriseDTO(
            id=enterprise.id,
            name=enterprise.name,
            website=enterprise.website,
            sector=enterprise.sector,
            approximate_size=enterprise.approximate_size,
            location=enterprise.location,
            plaque=enterprise.plaque,
            plaque_id=enterprise.plaque_rel_id,
            latitude=enterprise.latitude,
            longitude=enterprise.longitude,
            scraping_status=enterprise.scraping_status,
            scraped_data=enterprise.scraped_data,
            ai_hypotheses=enterprise.ai_hypotheses,
            ai_tailored_pitch=enterprise.ai_tailored_pitch,
            ai_key_questions=enterprise.ai_key_questions,
            ai_potential_objections=enterprise.ai_potential_objections,
            is_ready_for_conversion=enterprise.is_ready_for_conversion,
            conversion_score=enterprise.conversion_score,
            recommended_solution=enterprise.recommended_solution,
            existing_crm_data=enterprise.existing_crm_data,
            siren=enterprise.siren,
            siret=enterprise.siret,
            kaabu_organization_id=enterprise.kaabu_organization_id,
            arrowsphere_tenant_id=enterprise.arrowsphere_tenant_id,
            sync_status=enterprise.sync_status,
            last_sync_date=enterprise.last_sync_date
        )


class ProcessLiveCopilotTurnUseCase(BaseUseCase[Tuple[int, str, Any], LiveCopilotTurnDTO]):
    """
    Copilote en Temps Réel pendant la visite :
    Reçoit un nouveau segment vocal/textuel, interroge le Core AI en continu
    et retourne la proposition commerciale ajustée pour affichage instantané sur mobile.
    """
    def execute(self, params: Tuple[int, str, Any]) -> LiveCopilotTurnDTO:
        enterprise_id, new_transcript_chunk, user = params
        from apps.ai_core.access import require_visible_enterprise
        require_visible_enterprise(user,enterprise_id)

        try:
            enterprise = Enterprise.objects.get(pk=enterprise_id)
        except Enterprise.DoesNotExist:
            raise EnterpriseNotFoundException(enterprise_id)

        prep, _ = VisitPreparation.objects.get_or_create(
            enterprise=enterprise,
            defaults={"salesperson": user if (user and user.is_authenticated) else None}
        )

        session, _ = LiveVisitSession.objects.get_or_create(
            preparation=prep,
            enterprise=enterprise,
            salesperson=user if (user and user.is_authenticated) else prep.salesperson,
            session_status='ACTIVE'
        )

        # Accumulation du texte
        if new_transcript_chunk:
            session.live_transcript = (session.live_transcript + " " + new_transcript_chunk).strip()

        # Inférence Core AI en direct avec préservation des offres déjà sélectionnées
        ai_client = CoreAISalesClient()
        existing_packages = session.live_proposition.get("recommended_packages") if isinstance(session.live_proposition, dict) else None
        live_res = ai_client.analyze_live_copilot_turn(
            transcript_text=session.live_transcript,
            enterprise_name=enterprise.name,
            sector=enterprise.sector or "Services B2B",
            accumulated_needs=session.detected_needs,
            accumulated_objections=session.detected_objections,
            existing_packages=existing_packages,
            enterprise_id=enterprise.pk,user=user,
        )

        session.detected_needs = live_res.get("detected_needs", [])
        session.detected_objections = live_res.get("detected_objections", [])
        session.live_proposition = live_res.get("realtime_proposition", {})
        session.save()

        return LiveCopilotTurnDTO(
            session_id=session.id,
            enterprise_id=enterprise.id,
            enterprise_name=enterprise.name,
            active_sentiment=live_res.get("active_sentiment", "En discussion"),
            detected_needs=session.detected_needs,
            detected_objections=session.detected_objections,
            realtime_proposition=session.live_proposition,
            coaching_tip=live_res.get("coaching_tip", "")
        )


class ToggleLivePackageUseCase(BaseUseCase[Tuple[int, str, bool, Any], Dict[str, Any]]):
    """
    Permet au commercial de cocher/décocher une offre recommandée en plein live.
    Recalcule instantanément le MRR total et persiste la sélection.
    """
    def execute(self, params: Tuple[int, str, bool, Any]) -> Dict[str, Any]:
        enterprise_id, service_id, checked, user = params
        from apps.ai_core.access import require_visible_enterprise
        require_visible_enterprise(user, enterprise_id)

        try:
            enterprise = Enterprise.objects.get(pk=enterprise_id)
        except Enterprise.DoesNotExist:
            raise EnterpriseNotFoundException(enterprise_id)

        session = LiveVisitSession.objects.filter(enterprise=enterprise, session_status='ACTIVE').order_by('-updated_at').first()
        if not session:
            prep = VisitPreparation.objects.filter(enterprise=enterprise).order_by('-created_at').first()
            if not prep:
                prep = VisitPreparation.objects.create(enterprise=enterprise, salesperson=user if (user and user.is_authenticated) else None)
            session = LiveVisitSession.objects.create(
                preparation=prep,
                enterprise=enterprise,
                salesperson=user if (user and user.is_authenticated) else prep.salesperson,
                session_status='ACTIVE'
            )

        prop = session.live_proposition or {}
        packages = prop.get("recommended_packages", [])
        for pkg in packages:
            if pkg.get("service_id") == service_id:
                pkg["checked"] = checked
        prices = [pkg.get("monthly_price_usd") for pkg in packages if pkg.get("checked", True)]
        # An unknown price makes the total unknown; it is never counted as zero.
        total_monthly = round(sum(prices), 2) if prices and None not in prices else None

        prop["recommended_packages"] = packages
        prop["estimated_total_monthly_usd"] = total_monthly
        session.live_proposition = prop
        session.save()

        return {
            "session_id": session.id,
            "enterprise_id": enterprise.id,
            "realtime_proposition": prop
        }


class GenerateVisitReportWithAIUseCase(BaseUseCase[Tuple[int, Optional[str], Any], PostVisitReportResultDTO]):
    """
    Génère le compte-rendu définitif de la visite via le Core AI,
    l'enregistre dans VisitReport et transmet le dossier au KAM (ProspectDossier & BusinessTwin).
    """
    def execute(self, params: Tuple[int, Optional[str], Any]) -> PostVisitReportResultDTO:
        prep_id, explicit_transcript, user = params

        try:
            prep = VisitPreparation.objects.get(pk=prep_id)
        except VisitPreparation.DoesNotExist:
            raise VisitPreparationNotFoundException(prep_id)

        # Récupérer la transcription accumulée ou passée explicitement
        transcript = explicit_transcript or ""
        live_session = LiveVisitSession.objects.filter(preparation=prep).order_by('-updated_at').first()
        if not transcript and live_session:
            transcript = live_session.live_transcript

        if not transcript:
            transcript = f"Rendez-vous commercial avec la direction de {prep.enterprise.name} pour qualifier les besoins de connectivité et collaboration."

        # 1. Traitement via BANTQualificationService et intelligence de rentabilité
        start_ai_time = time.perf_counter()
        qualification_service = BANTQualificationService()
        enterprise_dict = {
            'name': prep.enterprise.name,
            'sector': prep.enterprise.sector or 'Services',
            'approximate_size': prep.enterprise.approximate_size or '10',
            'location': prep.enterprise.location or prep.enterprise.plaque,
            'contact_name': f"{user.first_name} {user.last_name}".strip() if (user and user.is_authenticated) else "Le Dirigeant",
        }
        qual_res = qualification_service.process_visit_transcription(transcript, enterprise_dict)
        ai_duration_sec = round(time.perf_counter() - start_ai_time, 2)

        # 2. Fusionner les offres cochées en direct par le commercial avec les besoins confirmés (si échange exploitable)
        confirmed_needs = list(qual_res.detected_needs)
        if qual_res.bant.status != 'INSUFFICIENT_DATA' and live_session and isinstance(live_session.live_proposition, dict):
            live_pkgs = live_session.live_proposition.get("recommended_packages", [])
            for pkg in live_pkgs:
                pkg_name = pkg.get("name")
                if pkg.get("checked", True) and pkg_name and pkg_name not in confirmed_needs:
                    confirmed_needs.append(pkg_name)

        # Préparation du payload enrichi
        ai_payload = {
            "processing_time_seconds": ai_duration_sec,
            "bant": {
                "budget_score": qual_res.bant.budget_score,
                "authority_score": qual_res.bant.authority_score,
                "need_score": qual_res.bant.need_score,
                "timeline_score": qual_res.bant.timeline_score,
                "total_score": qual_res.bant.total_score,
                "status": qual_res.bant.status,
                "disqualification_reason": qual_res.bant.disqualification_reason,
            },
            "coi": {
                "impacted_employees": qual_res.coi.impacted_employees,
                "downtime_hours_per_month": qual_res.coi.downtime_hours_per_month,
                "hourly_wage_usd": qual_res.coi.hourly_wage_usd,
                "monthly_payroll_loss_usd": qual_res.coi.monthly_payroll_loss_usd,
                "monthly_lost_sales_usd": qual_res.coi.monthly_lost_sales_usd,
                "total_monthly_coi_usd": qual_res.coi.total_monthly_coi_usd,
                "annual_coi_usd": qual_res.coi.annual_coi_usd,
            },
            "packages": [
                {
                    "tier": p.tier,
                    "name": p.name,
                    "monthly_price_usd": p.monthly_price_usd,
                    "estimated_msp_cost_usd": p.estimated_msp_cost_usd,
                    "gross_margin_percent": p.gross_margin_percent,
                    "monthly_net_gain_usd": p.monthly_net_gain_usd,
                    "roi_percent": p.roi_percent,
                    "key_features": p.key_features,
                    "pitch": p.pitch,
                    "objection_killer": p.objection_killer,
                }
                for p in qual_res.packages
            ],
            "email_j1": qual_res.email_follow_up_j1,
            "email_j4": qual_res.email_follow_up_j4,
            "technical_handover_specs": qual_res.technical_handover_specs,
        }

        # Création / Mise à jour du VisitReport
        report, _ = VisitReport.objects.get_or_create(
            preparation=prep,
            defaults={
                "raw_transcript": transcript,
                "executive_summary": qual_res.executive_summary,
                "confirmed_needs": confirmed_needs,
                "objections_raised": qual_res.detected_objections,
                "actions_todo": [f"Envoyer proposition {qual_res.recommended_tier}", "Bloquer date raccordement technique"],
                "follow_up_email_draft": qual_res.email_follow_up_j1,
                "original_ai_output": ai_payload
            }
        )
        report.raw_transcript = transcript
        report.executive_summary = qual_res.executive_summary
        report.confirmed_needs = confirmed_needs
        report.objections_raised = qual_res.detected_objections
        report.actions_todo = [f"Envoyer proposition {qual_res.recommended_tier}", "Bloquer date raccordement technique"]
        report.follow_up_email_draft = qual_res.email_follow_up_j1
        report.original_ai_output = ai_payload
        report.save()

        # Synchronisation automatique du parc des solutions implantées si contrat signé
        try:
            from kam.services.installed_offers_service import sync_installed_offer_on_signed_contract
            sync_installed_offer_on_signed_contract(
                enterprise=prep.enterprise,
                text_content=f"{transcript} {qual_res.executive_summary}",
                confirmed_needs=confirmed_needs,
                signed_offer_name=qual_res.recommended_tier,
            )
        except Exception as exc:
            logger.warning(f"[SalesUseCase] Erreur lors de la synchronisation d'offre implantée: {exc}")

        # Marquer la session live comme terminée
        if live_session:
            live_session.session_status = 'COMPLETED'
            live_session.save()

        # 3. Transmission automatique au KAM (ProspectDossier & BusinessTwin)
        transmit_usecase = TransmitVisitReportUseCase()
        dossier_id = transmit_usecase.execute((report.id, user))

        log_demo_event(
            'REPORT_GENERATED_AI',
            f"Rapport de visite généré et transmis au backoffice KAM pour : {prep.enterprise.name}",
            user=user if (user and user.is_authenticated) else None,
            metadata={"report_id": report.id, "dossier_id": dossier_id}
        )

        return PostVisitReportResultDTO(
            report_id=report.id,
            dossier_id=dossier_id,
            enterprise_name=prep.enterprise.name,
            executive_summary=report.executive_summary,
            confirmed_needs=report.confirmed_needs,
            objections_raised=report.objections_raised,
            actions_todo=report.actions_todo,
            follow_up_email_draft=report.follow_up_email_draft,
            bant_score=ai_payload["bant"],
            coi_metrics=ai_payload["coi"],
            tiered_packages=ai_payload["packages"],
            email_j1=qual_res.email_follow_up_j1,
            email_j4=qual_res.email_follow_up_j4,
            technical_handover_specs=qual_res.technical_handover_specs,
        )


class SubmitCoreAIFeedbackUseCase(BaseUseCase[Tuple[int, int, str, Any], CoreAIFeedbackDTO]):
    """
    Enregistre les retours d'évaluation humaine (note 1-5 étoiles, remarques)
    et les transmet au Core AI pour alimenter le dataset d'amélioration continue.
    """
    def execute(self, params: Tuple[int, int, str, Any]) -> CoreAIFeedbackDTO:
        report_id, rating, comments, user = params

        try:
            report = VisitReport.objects.get(pk=report_id)
        except VisitReport.DoesNotExist:
            raise VisitReportNotFoundException(report_id)

        from django.utils import timezone
        report.ai_feedback_rating = rating
        report.ai_feedback_comments = comments
        report.ai_feedback_sent_at = timezone.now()
        report.save()

        # Envoi au Core AI
        ai_client = CoreAISalesClient()
        corrected_output = {
            "executive_summary": report.executive_summary,
            "confirmed_needs": report.confirmed_needs,
            "objections_raised": report.objections_raised,
            "actions_todo": report.actions_todo
        }
        feedback_res = ai_client.submit_learning_feedback(
            report_id=report.id,
            original_ai_output=report.original_ai_output,
            human_corrected_output=corrected_output,
            rating=rating,
            comments=comments
        )

        log_demo_event(
            'AI_FEEDBACK_SUBMITTED',
            f"Feedback d'amélioration Core AI enregistré pour le rapport #{report.id} (Note: {rating}/5)",
            user=user if (user and user.is_authenticated) else None,
            metadata={"report_id": report.id, "rating": rating}
        )

        return CoreAIFeedbackDTO(
            report_id=report.id,
            rating=rating,
            comments=comments,
            status=feedback_res.get("status", "SUCCESS"),
            submitted_at=report.ai_feedback_sent_at.isoformat()
        )


# --- Legacy Use Cases Conservés et Adaptés ---

class SearchEnterprisesUseCase(BaseUseCase[str, List[Enterprise]]):
    def execute(self, query: str) -> List[Enterprise]:
        query = query.strip()
        if not query:
            return list(Enterprise.objects.all())

        # 1. Search in CRM Kaabu
        from sales.integrations.kaabu import KaabuClient
        kaabu_results = []
        try:
            client = KaabuClient()
            kaabu_results = client.search_organizations(name=query)
        except Exception:
            pass

        # 2. Synchronize Kaabu results into the local database
        for item in kaabu_results:
            kaabu_id = item.get("id")
            if kaabu_id:
                Enterprise.objects.update_or_create(
                    kaabu_organization_id=kaabu_id,
                    defaults={
                        "name": item.get("name"),
                        "website": item.get("website", ""),
                        "sector": item.get("sector", ""),
                        "approximate_size": item.get("size", ""),
                        "location": item.get("location", ""),
                        "siren": item.get("siren", ""),
                        "siret": item.get("siret", ""),
                        "sync_status": "SYNCED"
                    }
                )

        matched_ids = [item.get("id") for item in kaabu_results if item.get("id")]
        queryset = Enterprise.objects.filter(
            Q(name__icontains=query) | Q(sector__icontains=query) | Q(plaque__icontains=query) | Q(kaabu_organization_id__in=matched_ids)
        )

        if not queryset.exists():
            name_lower = query.lower()
            sector = "Services aux entreprises"
            size = "20-99 employés"
            location = "Paris"
            if any(k in name_lower for k in ["médical", "clinique", "cabinet", "hôpital", "médecin", "docteur", "santé"]):
                sector = "Médical / Santé"
                location = "Lyon"
            elif any(k in name_lower for k in ["tech", "soft", "digital", "numérique"]):
                sector = "Technologie / Numérique"
                size = "100-499 employés"
            elif any(k in name_lower for k in ["store", "super", "boutique", "vente", "commerce"]):
                sector = "Commerce / Retail"
                size = "2-19 employés"

            Enterprise.objects.create(
                name=query,
                website=f"https://{name_lower.replace(' ', '')}.cd",
                sector=sector,
                approximate_size=size,
                location=location
            )
            queryset = Enterprise.objects.filter(
                Q(name__icontains=query) | Q(sector__icontains=query)
            )

        return list(queryset)



class GetEnterprisesForMapUseCase(BaseUseCase[Tuple[Optional[str], bool, Optional[str]], List[EnterpriseMapDTO]]):
    def execute(self, params: Tuple[Optional[str], bool, Optional[str]]) -> List[EnterpriseMapDTO]:
        plaque, ready_only, search_query = params
        queryset = Enterprise.objects.all()

        if plaque and plaque.strip() and plaque.lower() != 'all':
            queryset = queryset.filter(Q(plaque__icontains=plaque.strip()) | Q(plaque_rel__name__icontains=plaque.strip()))

        if ready_only:
            queryset = queryset.filter(is_ready_for_conversion=True)

        if search_query and search_query.strip():
            q = search_query.strip()
            queryset = queryset.filter(
                Q(name__icontains=q) | Q(sector__icontains=q) | Q(location__icontains=q)
            )

        results = []
        for e in queryset:
            lat = e.latitude or -4.3033
            lng = e.longitude or 15.3083
            crm_status = e.existing_crm_data.get("crm_status", "PROSPECT") if e.existing_crm_data else "PROSPECT"
            results.append(EnterpriseMapDTO(
                id=e.id,
                name=e.name,
                sector=e.sector or "Services B2B",
                approximate_size=e.approximate_size or "10-49 employés",
                location=e.location or e.plaque,
                plaque=e.plaque,
                latitude=lat,
                longitude=lng,
                is_ready_for_conversion=e.is_ready_for_conversion,
                conversion_score=e.conversion_score,
                recommended_solution=e.recommended_solution or "Fibre Optique Pro Orange + Microsoft 365",
                existing_crm_status=crm_status,
            ))

        return results


class GetEnterpriseBriefUseCase(BaseUseCase[Tuple[int, Any], EnterpriseBriefDTO]):
    def execute(self, params: Tuple[int, Any]) -> EnterpriseBriefDTO:
        enterprise_id, user = params
        try:
            enterprise = Enterprise.objects.get(pk=enterprise_id)
        except Enterprise.DoesNotExist:
            raise EnterpriseNotFoundException(enterprise_id)

        prep = VisitPreparation.objects.filter(enterprise=enterprise).order_by('-created_at').first()
        if not prep:
            prep = VisitPreparation.objects.create(
                enterprise=enterprise,
                salesperson=user if (user and user.is_authenticated) else None,
                meeting_objective=f"Qualifier l'éligibilité aux offres Orange B2B et proposer le raccordement Fibre Pro.",
                hypothesis_to_verify="\n".join(enterprise.ai_hypotheses) if enterprise.ai_hypotheses else (
                    f"L'entreprise {enterprise.name} ({enterprise.sector}) nécessite une bascule vers Orange Business."
                ),
                custom_pitch=enterprise.ai_tailored_pitch or f"Présenter l'offre {enterprise.recommended_solution}.",
                key_questions="\n".join(enterprise.ai_key_questions) if enterprise.ai_key_questions else (
                    "1. Quelle est votre connexion actuelle ?\n2. Combien de postes connectés ?"
                )
            )

        # 1. Génération dynamique du Brief 30s & Découverte selon le secteur
        sector_lower = (enterprise.sector or "").lower()
        if any(w in sector_lower for w in ["banque", "finance", "assurance", "microfinance", "audit"]):
            target_offer = "Fibre Optique Dédiée (GTR 4h) + SD-WAN Multi-sites & Secours 4G"
            golden_questions = [
                "Combien de transactions et requêtes bancaires transitent par jour entre votre siège et vos agences ?",
                "Quel est l'impact financier d'une coupure réseau de plus de 30 minutes sur vos opérations de guichet ?",
                "Disposez-vous d'une double adduction avec bascule automatique 4G/Fibre sans coupure ?",
                "Comment sauvegardez-vous les données clients sensibles hors de votre salle serveurs locale ?",
                "Quels sont vos besoins de connectivité sécurisée pour vos cadres en mission internationale ?"
            ]
            competitor_alert = "Concurrents probables : Vodacom Business / Liquid Telecom — Mettre en avant la GTR 4h garantie et le NOC Orange RDC 24/7."
        elif any(w in sector_lower for w in ["santé", "sante", "clinique", "hôpital", "hopital", "pharmacie", "médical"]):
            target_offer = "Fibre Pro Orange (50 Mbps) + Cloud Backup Souverain & Cyberdéfense"
            golden_questions = [
                "Utilisez-vous un logiciel de gestion des dossiers patients connecté au réseau ?",
                "Vos équipements d'imagerie et d'analyses médicales nécessitent-ils un transfert de fichiers lourds ?",
                "En cas de coupure de courant ou de panne, vos dossiers médicaux restent-ils accessibles ?",
                "Comment protégez-vous votre réseau contre les attaques par ransomware ciblant les cliniques ?",
                "Souhaitez-vous un standard téléphonique IP pour gérer les urgences sans ligne occupée ?"
            ]
            competitor_alert = "Concurrents probables : Fournisseurs locaux / Canalbox — Insister sur la souveraineté des datacenters Orange en RDC et la haute disponibilité."
        elif any(w in sector_lower for w in ["mine", "industrie", "logistique", "transport", "usine", "construction"]):
            target_offer = "Liaison Spécialisée BLR/Fibre + Flotte Mobile Entreprise & Pass Roaming Pro"
            golden_questions = [
                "Vos dépôts, usines et sites miniers distants sont-ils interconnectés en temps réel avec la direction ?",
                "Vos superviseurs et expatriés ont-ils besoin de forfaits voix/data utilisables sans surtaxe à l'étranger ?",
                "Quel système de géolocalisation et suivi télématique utilisez-vous pour votre flotte de camions ?",
                "Avez-vous une redondance télécom pour assurer la continuité des expéditions 24/7 ?",
                "Les communications entre équipes terrain se font-elles par flotte mobile gratuite inter-SIM ?"
            ]
            competitor_alert = "Concurrents probables : Airtel / VSAT tiers — Mettre en avant le réseau terrestre unifié Orange et les accords roaming avantageux."
        elif any(w in sector_lower for w in ["commerce", "distribution", "hotel", "hôtel", "restaurant", "supermarché"]):
            target_offer = "Business Box Fibre Pro + Terminaux TPE Orange Money Pro Connectés"
            golden_questions = [
                "Quels moyens de paiement numériques proposez-vous à vos clients en caisse ?",
                "Vos caisses enregistreuses et terminaux de paiement fonctionnent-ils sans interruption ?",
                "Proposez-vous un Wi-Fi visiteurs sécurisé et séparé de votre réseau administratif ?",
                "Vos équipes de direction ont-elles accès aux rapports de vente à distance en temps réel ?",
                "Souhaitez-vous réduire vos commissions d'encaissement via les comptes Orange Money B2B ?"
            ]
            competitor_alert = "Concurrents probables : Canalbox / Connexions grand public — Insister sur la facturation entreprise avec RCCM, le SAV dédié et le paiement TPE intégré."
        elif any(w in sector_lower for w in ["éducation", "education", "université", "universite", "école", "ecole", "institut"]):
            target_offer = "Fibre Optique Campus Haut Débit + Pack Microsoft 365 Éducation & Teams"
            golden_questions = [
                "Combien d'étudiants et enseignants se connectent simultanément sur votre réseau Wi-Fi ?",
                "Utilisez-vous une plateforme de cours en ligne ou de gestion de scolarité ?",
                "Disposez-vous d'adresses emails institutionnelles (@ecole.cd) pour vos professeurs ?",
                "Avez-vous besoin de filtrer l'accès aux contenus inappropriés sur le réseau du campus ?",
                "Souhaitez-vous regrouper toutes vos licences Office sous un contrat éducation avantageux ?"
            ]
            competitor_alert = "Concurrents probables : Fournisseurs grand public — Insister sur la bande passante dédiée et la suite Microsoft 365 officielle."
        else:
            target_offer = "Fibre Pro Orange (50 Mbps symétrique) + Microsoft 365 Business & Teams"
            golden_questions = [
                "Vos collaborateurs partagent-ils leurs documents via un cloud sécurisé avec historique de versions ?",
                "Vos réunions en visioconférence Teams/Zoom souffrent-elles de ralentissements ou décalages ?",
                "Comment gérez-vous les déplacements professionnels de vos consultants à l'étranger ?",
                "Avez-vous un standard virtuel avec numéro d'accueil unique pour votre entreprise ?",
                "Êtes-vous satisfait du temps de réponse du support technique de votre opérateur actuel ?"
            ]
            competitor_alert = "Concurrents probables : Vodacom / Airtel — Insister sur le support dédié B2B Orange, l'IP fixe offerte et la GTR 4h."

        services = ServiceCatalog.objects.all()[:3]
        rec_services = [
            {"id": s.id, "name": s.name, "category": s.category, "description": s.description, "benefits": s.benefits}
            for s in services
        ]

        # 2. Évaluation BANT & Coût de l'Inaction pré-visite
        bant_eval = BANTQualificationService().evaluate_enterprise_brief(enterprise)
        coi_eval = ROICalculatorService.calculate_custom_coi(
            impacted_employees=12 if "santé" in sector_lower or "clinique" in (enterprise.name).lower() else 6,
            downtime_hours_per_month=6.0,
            hourly_wage_usd=12.0
        )

        return EnterpriseBriefDTO(
            enterprise_id=enterprise.id,
            enterprise_name=enterprise.name,
            sector=enterprise.sector or "Services B2B",
            approximate_size=enterprise.approximate_size or "Non précisée",
            location=enterprise.location or enterprise.plaque,
            plaque=enterprise.plaque,
            conversion_score=enterprise.conversion_score,
            recommended_solution=enterprise.recommended_solution or target_offer,
            meeting_objective=prep.meeting_objective,
            hypothesis_to_verify=prep.hypothesis_to_verify,
            custom_pitch=prep.custom_pitch,
            key_questions=prep.key_questions,
            ai_hypotheses=enterprise.ai_hypotheses,
            ai_potential_objections=enterprise.ai_potential_objections,
            recommended_catalog_services=rec_services,
            target_offer=target_offer,
            golden_questions=golden_questions,
            competitor_alert=competitor_alert,
            bant_status=bant_eval['status'],
            bant_score=bant_eval['total_score'],
            is_disqualified=bant_eval['is_disqualified'],
            disqualification_reason=bant_eval['disqualification_reason'],
            roi_pitch=bant_eval['action_recommendation'],
            coi_estimated_monthly=coi_eval['total_monthly_coi_usd'],
        )


class GetSalespersonActivityUseCase(BaseUseCase[Any, SalespersonActivityDTO]):
    def execute(self, user: Any) -> SalespersonActivityDTO:
        if not user or not user.is_authenticated:
            return SalespersonActivityDTO(
                active_meetings=[
                    {"id": 1, "enterprise_name": "Clinique Reine Astrid", "scheduled_date": "Aujourd'hui à 14:30", "objective": "Fibre Pro & Cloud", "status": "IN_PROGRESS"}
                ],
                recent_reports=[
                    {"id": 1, "enterprise_name": "Pharmacie du Centre", "date": "Hier", "summary": "Intérêt confirmé.", "status": "TRANSMIS_BACKOFFICE"}
                ],
                total_visits_count=18,
                total_transmitted_count=14,
                conversion_rate=77.8
            )

        preparations = VisitPreparation.objects.filter(salesperson=user).order_by('-created_at')[:10]
        reports = VisitReport.objects.filter(preparation__salesperson=user).order_by('-created_at')[:10]

        active_meetings = [
            {
                "id": p.id,
                "enterprise_name": p.enterprise.name,
                "scheduled_date": p.scheduled_date.strftime('%d/%m/%Y %H:%M') if p.scheduled_date else p.created_at.strftime('%d/%m/%Y'),
                "objective": p.meeting_objective,
                "status": "SCHEDULED"
            }
            for p in preparations
        ]

        recent_reports = [
            {
                "id": r.id,
                "enterprise_name": r.preparation.enterprise.name,
                "date": r.created_at.strftime('%d/%m/%Y'),
                "summary": r.executive_summary,
                "status": "REPORTED"
            }
            for r in reports
        ]

        total_visits = preparations.count()
        total_transmitted = reports.count()
        conversion_rate = round((total_transmitted / total_visits * 100), 1) if total_visits > 0 else 0.0

        return SalespersonActivityDTO(
            active_meetings=active_meetings,
            recent_reports=recent_reports,
            total_visits_count=total_visits,
            total_transmitted_count=total_transmitted,
            conversion_rate=conversion_rate,
        )


class CreateVisitPreparationUseCase(BaseUseCase[Tuple[int, Any], VisitPreparation]):
    def execute(self, params: Tuple[int, Any]) -> VisitPreparation:
        enterprise_id, user = params
        try:
            enterprise = Enterprise.objects.get(pk=enterprise_id)
        except Enterprise.DoesNotExist:
            raise EnterpriseNotFoundException(enterprise_id)

        prep = VisitPreparation.objects.create(
            enterprise=enterprise,
            salesperson=user if (user and user.is_authenticated) else None,
            meeting_objective=f"Qualifier l'éligibilité réseau et les besoins de collaboration pour {enterprise.name}.",
            hypothesis_to_verify="\n".join(enterprise.ai_hypotheses) if enterprise.ai_hypotheses else (
                f"L'entreprise {enterprise.name} utilise des connexions non professionnelles."
            ),
            custom_pitch=enterprise.ai_tailored_pitch or "Mettre en avant notre offre Fibre Optique Pro Orange B2B.",
            key_questions="\n".join(enterprise.ai_key_questions) if enterprise.ai_key_questions else "1. Quelle est votre connexion ?"
        )
        return prep


class CreateVisitReportUseCase(BaseUseCase[Tuple[int, str, Optional[str], Any], VisitReport]):
    """
    Génère le compte-rendu de visite du commercial terrain directement via le Core AI (Gemini).
    Remplace les anciens gabarits statiques par une vraie analyse d'intelligence commerciale.
    """
    def execute(self, params: Tuple[int, str, Optional[str], Any]) -> VisitReport:
        prep_id, raw_transcript, audio_file_path, user = params
        try:
            prep = VisitPreparation.objects.get(pk=prep_id)
        except VisitPreparation.DoesNotExist:
            raise VisitPreparationNotFoundException(prep_id)

        # Délégation directe au moteur Core AI d'analyse de visite
        ai_use_case = GenerateVisitReportWithAIUseCase()
        result_dto = ai_use_case.execute((prep_id, raw_transcript, user))

        report = VisitReport.objects.get(pk=result_dto.report_id)
        if audio_file_path:
            report.audio_file_path = audio_file_path
            report.save(update_fields=['audio_file_path'])

        return report


class TransmitVisitReportUseCase(BaseUseCase[Tuple[int, Any], int]):
    def execute(self, params: Tuple[int, Any]) -> int:
        report_id, user = params
        try:
            report = VisitReport.objects.get(pk=report_id)
        except VisitReport.DoesNotExist:
            raise VisitReportNotFoundException(report_id)

        enterprise = report.preparation.enterprise
        problems = report.objections_raised
        tools = []

        profile = {
            "sector": enterprise.sector or "Services",
            "company_size_estimate": enterprise.approximate_size or "2-19 employés",
            "locations_count": 1,
            "current_problems": problems,
            "current_tools": tools,
            "company_name": enterprise.name
        }

        ai_out = report.original_ai_output or {}
        raw_conv_data = {
            "profile": profile,
            "executive_summary": report.executive_summary,
            "bant": ai_out.get("bant", {}),
            "coi": ai_out.get("coi", {}),
            "packages": ai_out.get("packages", []),
            "technical_handover_specs": ai_out.get("technical_handover_specs", {}),
            "email_j1": ai_out.get("email_j1", ""),
            "email_j4": ai_out.get("email_j4", ""),
        }

        dossier, created = ProspectDossier.objects.get_or_create(
            visit_report=report,
            defaults={
                "source": ProspectDossier.OUTBOUND_VISIT,
                "status": ProspectDossier.NEW,
                "contact_name": enterprise.name,
                "raw_conversation_data": raw_conv_data
            }
        )
        if not created:
            dossier.raw_conversation_data = raw_conv_data
            dossier.save()

        from kam.dispatch_engine import dispatch_dossier
        dispatch_dossier(dossier)

        # 2. Enrichissement du Business Twin avec métriques financières chiffrées (COI & Gains)
        coi_data = ai_out.get("coi", {})
        monthly_coi = coi_data.get("total_monthly_coi_usd", 740.0)
        annual_coi = coi_data.get("annual_coi_usd", monthly_coi * 12)
        
        current_state = [
            f"Pertes de productivité et ventes : {monthly_coi:,.0f} $/mois ({annual_coi:,.0f} $/an) dues aux coupures et lenteurs.",
            report.executive_summary
        ]
        proposed_state = [
            "Garantie de continuité d'activité 99.9% avec Fibre Dédiée Orange & Secours 4G.",
            f"Gain net de productivité estimé : +{monthly_coi - 320:,.0f} $/mois dès le premier mois."
        ]
        roadmap = [
            "Étape 1 : Cession technique (Technical Handover Pack) et test d'adduction",
            "Étape 2 : Raccordement Fibre Optique Pro & bascule de nuit",
            "Étape 3 : Déploiement suite collaborative sécurisée & suivi d'adoption"
        ]

        recommended_services_data = []
        for need_name in report.confirmed_needs:
            try:
                s = ServiceCatalog.objects.get(name__icontains=need_name[:10])
                recommended_services_data.append({
                    "service_id": s.id,
                    "name": s.name,
                    "category": s.category,
                    "priority": "HIGH",
                    "reasoning": s.description
                })
            except ServiceCatalog.DoesNotExist:
                pass

        BusinessTwin.objects.get_or_create(
            prospect_dossier=dossier,
            defaults={
                "current_state": current_state,
                "proposed_state": proposed_state,
                "recommended_services": recommended_services_data,
                "roadmap": roadmap
            }
        )

        log_demo_event(
            'DOSSIER_TRANSMITTED',
            f"Rapport de visite transmis au KAM pour: {report.preparation.enterprise.name}",
            user=user if (user and user.is_authenticated) else None,
            metadata={"report_id": report.id, "dossier_id": dossier.id}
        )

        return dossier.id


class ProcessVoiceUploadUseCase(BaseUseCase[Tuple[Any, Optional[int], Any], VoiceUploadResultDTO]):
    def execute(self, params: Tuple[Any, Optional[int], Any]) -> VoiceUploadResultDTO:
        audio_file, prep_id, user = params

        enterprise_name = "le client"
        if prep_id:
            try:
                prep = VisitPreparation.objects.get(pk=prep_id)
                enterprise_name = prep.enterprise.name
            except VisitPreparation.DoesNotExist:
                pass

        os.makedirs(os.path.join(settings.MEDIA_ROOT, 'voice_uploads'), exist_ok=True)
        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'voice_uploads'), base_url='/media/voice_uploads/')
        filename = fs.save(audio_file.name, audio_file)
        uploaded_file_url = fs.url(filename)
        full_audio_path = fs.path(filename)

        from apps.ai_core.services.audio_transcription_service import transcribe_audio_with_gemini
        whisper_res = transcribe_audio_with_gemini(full_audio_path, language="fr")
        transcript = whisper_res.get("text", "").strip()
        success = whisper_res.get("success", False)
        if not success or not transcript:
            error_msg = whisper_res.get("error", "Transcription indisponible.")
            logger.warning(
                "[ProcessVoiceUpload] Transcription Gemini echouee pour %s: %s",
                enterprise_name, error_msg
            )
            transcript = (
                f"[Transcription automatique indisponible : {error_msg}] "
                "Veuillez compléter les notes manuellement dans le rapport."
            )

        log_demo_event(
            'AUDIO_RECORDED',
            f"Fichier audio de visite téléversé et transcrit via Gemini ({whisper_res.get('provider', 'gemini-audio')}) pour: {enterprise_name}",
            user=user,
            metadata={"filename": filename, "file_url": uploaded_file_url, "provider": whisper_res.get("provider")}
        )

        return VoiceUploadResultDTO(
            audio_file_path=uploaded_file_url,
            transcript=transcript,
            provider=whisper_res.get("provider", "gemini-audio")
        )


class SubmitVisitFormUseCase(BaseUseCase[Tuple[Dict[str, Any], Any], Dict[str, Any]]):
    def execute(self, params: Tuple[Dict[str, Any], Any]) -> Dict[str, Any]:
        data, user = params
        enterprise_id = data.get('enterprise_id')
        questionnaire_id = data.get('questionnaire_id')
        target_offer_name = data.get('target_offer_name') or "Fibre Optique Pro Orange"
        answers = data.get('answers', [])
        objections_noted = data.get('objections_noted', '')
        custom_notes = data.get('custom_notes', '')

        try:
            enterprise = Enterprise.objects.get(pk=enterprise_id)
        except Enterprise.DoesNotExist:
            raise EnterpriseNotFoundException(enterprise_id)

        questionnaire = None
        if questionnaire_id:
            try:
                from catalog.models import OfferQuestionnaire
                questionnaire = OfferQuestionnaire.objects.get(pk=questionnaire_id)
                target_offer_name = questionnaire.target_offer_name or target_offer_name
            except Exception:
                pass

        # 1. Calcul du score de qualification et extraction des besoins
        score = 80
        detected_needs = [target_offer_name]

        # Synthèse des réponses textuelles
        answers_summary_lines = []
        for a in answers:
            q_text = a.get('question_text', '')
            ans_val = a.get('answer', '')
            if isinstance(ans_val, list):
                ans_str = ", ".join(str(x) for x in ans_val)
            else:
                ans_str = str(ans_val)
            answers_summary_lines.append(f"- {q_text} : {ans_str}")

            # Enrichissement des besoins déduits
            if any(w in ans_str.lower() for w in ['secours', 'backup', '4g', 'oui']):
                if 'Backup Secours 4G Automatique' not in detected_needs:
                    detected_needs.append('Backup Secours 4G Automatique')
            if any(w in ans_str.lower() for w in ['visio', 'teams', 'onedrive', 'm365', 'collaboratif']):
                if 'Microsoft 365 Pro & Teams' not in detected_needs:
                    detected_needs.append('Microsoft 365 Pro & Teams')
            if any(w in ans_str.lower() for w in ['sécurité', 'firewall', 'ransomware', 'sauvegarde']):
                if 'Firewall UTM & Cloud Backup Souverain' not in detected_needs:
                    detected_needs.append('Firewall UTM & Cloud Backup Souverain')
            if any(w in ans_str.lower() for w in ['tpe', 'orange money', 'caisse']):
                if 'TPE Connecté Orange Money Pro' not in detected_needs:
                    detected_needs.append('TPE Connecté Orange Money Pro')

        # 2. Génération automatique du résumé exécutif pour le Back-Office
        answers_block = "\n".join(answers_summary_lines) if answers_summary_lines else "Réponses enregistrées dans le formulaire."
        ai_summary = (
            f"Visite de qualification effectuée pour {enterprise.name} ({enterprise.sector or 'Secteur B2B'}) "
            f"portant sur l'offre {target_offer_name}.\n\n"
            f"Synthèse des réponses fournies par le prospect :\n{answers_block}\n\n"
            f"Points d'attention / Objections : {objections_noted or 'Aucun blocage bloquant relevé.'}\n"
            f"Notes complémentaires de l'agent : {custom_notes or 'Intérêt confirmé pour une étude technique Orange.'}"
        )

        # 3. Création de la soumission VisitFormSubmission
        submission = VisitFormSubmission.objects.create(
            enterprise=enterprise,
            salesperson=user if (user and user.is_authenticated) else None,
            questionnaire=questionnaire,
            target_offer_name=target_offer_name,
            answers=answers,
            ai_summary=ai_summary,
            qualification_score=score,
            detected_needs=detected_needs,
            objections_noted=objections_noted,
            next_action="Étude d'éligibilité technique & Contact KAM sous 24h",
            status='QUALIFIED'
        )

        # 3.1 Marquage de l'entreprise comme visitée
        from django.utils import timezone
        enterprise.is_visited = True
        enterprise.last_visited_at = timezone.now()
        if user and user.is_authenticated:
            enterprise.last_visited_by = user
        enterprise.save(update_fields=['is_visited', 'last_visited_at', 'last_visited_by'])

        # 4. Création ou mise à jour de la VisitPreparation et VisitReport associée pour la continuité
        prep, _ = VisitPreparation.objects.get_or_create(
            enterprise=enterprise,
            defaults={
                'salesperson': user if (user and user.is_authenticated) else None,
                'meeting_objective': f"Qualifier le besoin pour l'offre {target_offer_name}",
                'hypothesis_to_verify': f"Le prospect recherche une solution performante pour {enterprise.name}",
                'custom_pitch': f"Présentation de l'offre {target_offer_name}",
                'key_questions': "\n".join(answers_summary_lines[:3]) if answers_summary_lines else "Questions formulaires"
            }
        )
        if user and user.is_authenticated and prep.salesperson != user:
            prep.salesperson = user
            prep.save(update_fields=['salesperson'])

        report, created = VisitReport.objects.get_or_create(
            preparation=prep,
            defaults={
                'executive_summary': ai_summary,
                'confirmed_needs': detected_needs,
                'objections_raised': [objections_noted] if objections_noted else ["Étude tarifaire demandée"],
                'actions_todo': [
                    "Transmettre le dossier technique à l'équipe Avant-Vente Orange",
                    "Programmer un appel de cadrage KAM sous 24h"
                ],
                'follow_up_email_draft': f"Bonjour,\n\nSuite à notre échange concernant l'offre {target_offer_name}, nos équipes techniques Orange RDC finalisent votre proposition personnalisée.\n\nCordialement,\nOrange Business RDC"
            }
        )
        if not created:
            report.executive_summary = ai_summary
            report.confirmed_needs = detected_needs
            if objections_noted:
                report.objections_raised = [objections_noted]
            report.save(update_fields=['executive_summary', 'confirmed_needs', 'objections_raised'])

        # 5. Transmission automatique au KAM
        from kam.models import ProspectDossier
        from accounts.models import User

        kam_user = User.objects.filter(role='KAM', is_available=True).first()
        if not kam_user:
            kam_user = User.objects.filter(role='KAM').first()

        dossier, _ = ProspectDossier.objects.get_or_create(
            visit_report=report,
            defaults={
                'source': ProspectDossier.OUTBOUND_VISIT,
                'kam': kam_user,
                'status': ProspectDossier.NEW,
                'contact_name': enterprise.name,
                'phone': getattr(enterprise, 'phone', '') or '',
                'billing_address': getattr(enterprise, 'location', '') or '',
                'internal_kam_notes': f"Dossier qualifié via formulaire terrain Onbora [{target_offer_name}].\n\n{ai_summary}",
                'raw_conversation_data': {
                    'target_offer_name': target_offer_name,
                    'answers': answers,
                    'detected_needs': detected_needs,
                    'qualification_score': score,
                }
            }
        )

        log_demo_event(
            'VISIT_FORM_SUBMITTED',
            f"Formulaire de visite soumis pour {enterprise.name} ({target_offer_name}) - Transmis au Back-Office KAM",
            user=user if (user and user.is_authenticated) else None,
            metadata={"submission_id": submission.id, "score": score, "report_id": report.id}
        )

        return {
            "submission_id": submission.id,
            "report_id": report.id,
            "enterprise_id": enterprise.id,
            "enterprise_name": enterprise.name,
            "target_offer_name": target_offer_name,
            "qualification_score": score,
            "ai_summary": ai_summary,
            "detected_needs": detected_needs,
            "next_action": submission.next_action,
            "status": submission.status,
            "created_at": submission.created_at.isoformat()
        }

