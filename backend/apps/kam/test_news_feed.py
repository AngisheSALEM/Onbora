import uuid
from datetime import timedelta

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from sales.models import Enterprise, Plaque
from kam.models import B2BNewsFeedItem, KamVisitReport
from kam.services.news_feed_service import B2BNewsFeedService
from ai_core.services.commercial_signal_scorer import commercial_signal_scorer

User = get_user_model()


class B2BNewsFeedServiceTestCase(TestCase):
    def setUp(self):
        self.kam_user = User.objects.create_user(
            username="kam_tester",
            email="kam_tester@onbora.cd",
            password="testpassword123",
            role="KAM"
        )
        self.plaque = Plaque.objects.create(
            code="KIN-GOMBE-TEST",
            name="Kinshasa - Gombe Test",
            city="Kinshasa"
        )
        self.enterprise = Enterprise.objects.create(
            name="Banque Commerciale du Congo (Test)",
            sector="Banque & Finance",
            location="Kinshasa",
            plaque=self.plaque.name,
            plaque_rel=self.plaque,
            assigned_kam=self.kam_user
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.kam_user)

    def test_seed_and_get_feed(self):
        NewsFeedFixtures.seed_sample_news(self.kam_user)
        feed_data = B2BNewsFeedService.get_feed(self.kam_user, feed_type='ALL')
        self.assertGreaterEqual(feed_data["total_count"], 5)
        self.assertIn("counters", feed_data)
        self.assertGreater(feed_data["counters"]["portfolio"], 0)
        self.assertGreater(feed_data["counters"]["web_discovery"], 0)
        self.assertIn("strong_signals", feed_data["counters"])
        self.assertIn("weak_signals", feed_data["counters"])
        self.assertEqual(feed_data["counters"]["strong_signals"], 0)
        self.assertGreater(feed_data["counters"]["weak_signals"], 0)

    def test_feed_filtering_by_type_and_signal(self):
        NewsFeedFixtures.seed_sample_news(self.kam_user)
        
        # Portfolio only
        portfolio_feed = B2BNewsFeedService.get_feed(self.kam_user, feed_type='PORTFOLIO')
        for item in portfolio_feed["items"]:
            self.assertFalse(item.is_web_discovery)

        # Web discovery only
        web_feed = B2BNewsFeedService.get_feed(self.kam_user, feed_type='WEB_DISCOVERY')
        for item in web_feed["items"]:
            self.assertTrue(item.is_web_discovery)

        # Filtering is tested with an explicitly recorded strength, not a positive default.
        B2BNewsFeedItem.objects.create(enterprise=self.enterprise, title='Signal explicite',
                                      signal_strength='STRONG', signal_score=80)
        # Filter by Strong signals
        strong_feed = B2BNewsFeedService.get_feed(self.kam_user, signal_strength='STRONG')
        self.assertGreater(len(strong_feed["items"]), 0)
        for item in strong_feed["items"]:
            self.assertEqual(item.signal_strength, 'STRONG')
            self.assertGreaterEqual(item.signal_score, 70)

        # Filter by Weak signals
        weak_feed = B2BNewsFeedService.get_feed(self.kam_user, signal_strength='WEAK')
        self.assertGreater(len(weak_feed["items"]), 0)
        for item in weak_feed["items"]:
            self.assertEqual(item.signal_strength, 'WEAK')
            self.assertLess(item.signal_score, 70)

    def test_navigation_badges_track_new_items_per_user_and_scope(self):
        url = reverse('kam-feed-navigation')
        other_kam = User.objects.create_user(username='other_badge_kam', role='KAM')
        B2BNewsFeedItem.objects.create(title='Lead visible', is_web_discovery=True, signal_strength='WEAK')
        B2BNewsFeedItem.objects.bulk_create([
            B2BNewsFeedItem(title=f'Signal {index}', enterprise=self.enterprise, signal_strength='STRONG', signal_score=80) for index in range(12)
        ])
        self.assertEqual(self.client.get(url).json(), {'leads': 1, 'portfolio': 12, 'notifications': 12})

        self.assertEqual(self.client.post(url, {'scope': 'leads'}).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.client.get(url).json(), {'leads': 0, 'portfolio': 12, 'notifications': 12})
        self.assertFalse(B2BNewsFeedItem.objects.filter(is_read=True).exists())

        self.assertEqual(self.client.post(url, {'scope': 'notifications'}).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.client.get(url).json(), {'leads': 0, 'portfolio': 12, 'notifications': 0})
        self.assertEqual(self.client.post(url, {'scope': 'portfolio'}).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.client.get(url).json(), {'leads': 0, 'portfolio': 0, 'notifications': 0})

        B2BNewsFeedItem.objects.create(
            title='Lead ajouté avec une source ancienne', is_web_discovery=True, signal_strength='STRONG', signal_score=80,
            published_at=timezone.now() - timedelta(days=5),
        )
        self.assertEqual(self.client.get(url).json(), {'leads': 1, 'portfolio': 0, 'notifications': 1})

        self.client.force_authenticate(user=other_kam)
        self.assertEqual(self.client.get(url).json(), {'leads': 2, 'portfolio': 0, 'notifications': 1})
        self.assertEqual(self.client.post(url, {'scope': 'all'}).status_code, status.HTTP_400_BAD_REQUEST)

    def test_discovery_prioritizes_photos_before_applying_the_limit(self):
        now = timezone.now()
        recent = B2BNewsFeedItem.objects.create(
            title="Lead récent", is_web_discovery=True, published_at=now,
        )
        older_photo = B2BNewsFeedItem.objects.create(
            title="Ancien lead avec photo", is_web_discovery=True,
            published_at=now - timedelta(days=2),
            company_photo_url="https://encrypted-tbn0.gstatic.com/images?q=older",
        )
        recent_photo = B2BNewsFeedItem.objects.create(
            title="Lead récent avec photo", is_web_discovery=True,
            published_at=now - timedelta(days=1),
            company_photo_url="https://encrypted-tbn0.gstatic.com/images?q=recent",
        )
        discovery = B2BNewsFeedService.get_feed(self.kam_user, feed_type='WEB_DISCOVERY', limit=2)
        self.assertEqual(discovery['items'], [recent_photo, older_photo])
        all_news = B2BNewsFeedService.get_feed(self.kam_user, limit=1)
        self.assertEqual(all_news['items'], [recent])

    def test_local_filter_uses_kam_city_and_paginates_before_serialization(self):
        self.kam_user.location = "Kinshasa (Gombe)"
        self.kam_user.save(update_fields=["location"])
        photo_url = "https://encrypted-tbn0.gstatic.com/images?q=local"
        lead_with_photo = B2BNewsFeedItem.objects.create(
            title="Kinshasa illustré", is_web_discovery=True,
            discovered_location="Kinshasa, Kinshasa", company_photo_url=photo_url,
        )
        local_account = Enterprise.objects.create(name="Compte local", location="Kinshasa")
        other_local_lead = B2BNewsFeedItem.objects.create(
            title="Kinshasa", is_web_discovery=True, enterprise=local_account,
        )
        B2BNewsFeedItem.objects.create(
            title="Lead Lubumbashi", is_web_discovery=True, discovered_location="Lubumbashi", enterprise=local_account,
        )
        url = reverse("kam-feed-list")
        params = {"type": "WEB_DISCOVERY", "area": "local", "limit": 1}
        first = self.client.get(url, params).json()
        last = self.client.get(url, {**params, "page": 2}).json()
        self.assertEqual((first["count"], first["page_count"], first["location"]), (2, 2, "Kinshasa"))
        self.assertEqual(first["results"][0]["id"], str(lead_with_photo.pk))
        self.assertEqual(last["results"][0]["id"], str(other_local_lead.pk))
        self.assertEqual(last["page"], 2)

        all_leads = self.client.get(url, {**params, "area": "all"}).json()
        self.assertEqual(all_leads["count"], 3)
        self.kam_user.location = ""
        self.kam_user.save(update_fields=["location"])
        fallback = self.client.get(url, params).json()
        self.assertEqual((fallback["count"], fallback["location"]), (3, ""))

    def test_legacy_acquisition_heading_is_presented_as_an_enterprise_profile(self):
        lead = B2BNewsFeedItem.objects.create(
            title="Banque — Opportunité d'acquisition B2B (Banque & Finance)",
            is_web_discovery=True, enterprise=self.enterprise, category="EXPANSION",
        )
        feed = self.client.get(reverse("kam-feed-list"), {"type": "WEB_DISCOVERY"}).json()
        card = feed["results"][0]
        self.assertEqual(card["display_title"], "Banque & Finance")
        self.assertEqual(card["lead_basis"], "Entreprise repérée")

        detail = self.client.get(reverse("kam-feed-commercial-action", args=[lead.pk])).json()
        self.assertEqual(detail["profile"]["title"], card["display_title"])
        self.assertEqual(detail["profile"]["activity_label"], card["lead_basis"])

    def test_lead_badges_distinguish_confirmed_needs_from_candidate_offers(self):
        self.enterprise.contact_email = "info@example.org"
        self.enterprise.save(update_fields=["contact_email"])
        candidate = B2BNewsFeedItem.objects.create(
            title="Signal avec offre à explorer", is_web_discovery=True, enterprise=self.enterprise,
            lead_offer_analysis={"status": "ready", "offers": [{"name": "Liaison Internet"}]},
        )
        known_only = B2BNewsFeedItem.objects.create(
            title="Entreprise repérée", is_web_discovery=True, discovered_location="Kinshasa",
            discovered_sector="Services",
        )
        KamVisitReport.objects.create(
            enterprise=self.enterprise, kam=self.kam_user, confirmed_needs=["Piste issue d’un brouillon"],
        )

        def statuses():
            with self.assertNumQueries(3):
                response = self.client.get(reverse("kam-feed-list"), {"type": "WEB_DISCOVERY"})
            self.assertEqual(response.status_code, 200)
            return {row["id"]: row["lead_qualification_status"] for row in response.data["results"]}

        self.assertEqual(statuses(), {str(candidate.pk): "incomplete", str(known_only.pk): "to_qualify"})
        KamVisitReport.objects.create(
            enterprise=self.enterprise, kam=self.kam_user, confirmed_needs=["Liaison entre les bureaux"],
            crm_payload={"reviewed_by": self.kam_user.pk},
        )
        self.assertEqual(statuses(), {str(candidate.pk): "qualified", str(known_only.pk): "to_qualify"})

        url = reverse("kam-feed-list")
        params = {"type": "WEB_DISCOVERY", "limit": 1}
        for status, result in (("qualified", candidate), ("to_qualify", known_only)):
            with self.subTest(status=status):
                payload = self.client.get(url, {**params, "qualification": status}).json()
                self.assertEqual(payload["count"], 1)
                self.assertEqual(payload["results"][0]["id"], str(result.pk))
        empty = self.client.get(url, {**params, "qualification": "incomplete"}).json()
        self.assertEqual((empty["count"], empty["results"]), (0, []))


    def test_commercial_signal_scorer_heuristics(self):
        # 1. Strong signal: incident / concurrent
        res_incident = commercial_signal_scorer.score_news(
            title="Panne majeure et coupure internet sur les sites miniers de l'opérateur concurrent",
            summary="Interruption des flux SCADA pendant 8 heures à Kolwezi",
            category="INCIDENT"
        )
        self.assertEqual(res_incident["signal_strength"], "WEAK")
        self.assertLess(res_incident["signal_score"], 70)
        self.assertIn("vérifier", res_incident["signal_rationale"].lower())

        # 2. Strong signal: expansion & nouvelles agences
        res_expansion = commercial_signal_scorer.score_news(
            title="Ouverture de 5 nouvelles agences bancaires à Lubumbashi",
            summary="Extension du réseau commercial et recrutement",
            category="EXPANSION"
        )
        self.assertEqual(res_expansion["signal_strength"], "WEAK")
        self.assertLess(res_expansion["signal_score"], 70)

        # 3. Weak signal: RSE & vœux
        res_weak = commercial_signal_scorer.score_news(
            title="Soirée des vœux institutionnels et remise des trophées RSE",
            summary="Événementiel interne de célébration et mécénat associatif",
            category="MANAGEMENT"
        )
        self.assertEqual(res_weak["signal_strength"], "WEAK")
        self.assertLess(res_weak["signal_score"], 70)
        self.assertIn("aucun déclencheur", res_weak["signal_rationale"].lower())

    def test_search_and_category_filter(self):
        NewsFeedFixtures.seed_sample_news(self.kam_user)
        
        # Filter by search
        search_feed = B2BNewsFeedService.get_feed(self.kam_user, search="Kolwezi")
        for item in search_feed["items"]:
            text_block = f"{item.title} {item.summary} {item.discovered_location} {item.commercial_angle}"
            self.assertTrue("Kolwezi" in text_block or "kolwezi" in text_block.lower())

    def test_mark_as_read_and_save_toggle(self):
        item = B2BNewsFeedItem.objects.create(
            title="Alerte Télécoms Rawbank",
            summary="Test d'alerte",
            enterprise=self.enterprise,
            is_read=False,
            is_saved=False
        )
        
        # Toggle read
        updated = B2BNewsFeedService.mark_as_read(str(item.id), is_read=True)
        self.assertTrue(updated.is_read)

        # Toggle save
        saved = B2BNewsFeedService.toggle_saved(str(item.id))
        self.assertTrue(saved.is_saved)

    def test_convert_web_discovery_to_portfolio(self):
        item = B2BNewsFeedItem.objects.create(
            title="Nouveau courtier minier",
            summary="Courtage de cobalt à Kolwezi",
            is_web_discovery=True,
            discovered_company_name="Katanga Cobalt Hub",
            discovered_sector="Mines & Négoce",
            discovered_location="Kolwezi",
            discovered_website="https://cobalthub.cd",
            discovered_size="30 salariés"
        )
        
        result = B2BNewsFeedService.convert_to_portfolio_account(str(item.id), self.kam_user)
        self.assertIn("enterprise_id", result)
        
        item.refresh_from_db()
        self.assertTrue(item.is_converted_to_portfolio)
        self.assertIsNotNone(item.enterprise)
        self.assertEqual(item.enterprise.name, "Katanga Cobalt Hub")
        self.assertEqual(item.enterprise.assigned_kam, self.kam_user)
        self.assertEqual(item.enterprise.current_connectivity, "")
        self.assertFalse(item.enterprise.installed_offers.exists())
        self.assertIsNone(result["overall_score"])

    def test_api_feed_endpoints_with_signal_filter(self):
        NewsFeedFixtures.seed_sample_news(self.kam_user)
        # 1. GET /api/kam/feed/
        res = self.client.get('/api/kam/feed/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("results", res.data)
        self.assertIn("counters", res.data)
        self.assertIn("strong_signals", res.data["counters"])
        self.assertIn("weak_signals", res.data["counters"])

        # Check fields in results
        first_item = res.data["results"][0]
        self.assertIn("signal_strength", first_item)
        self.assertIn("signal_score", first_item)
        self.assertIn("signal_rationale", first_item)

        # 2. GET /api/kam/feed/?signal=STRONG
        res_strong = self.client.get('/api/kam/feed/?signal=STRONG')
        self.assertEqual(res_strong.status_code, status.HTTP_200_OK)
        for it in res_strong.data["results"]:
            self.assertEqual(it["signal_strength"], "STRONG")

        # 3. GET /api/kam/feed/?signal=WEAK
        res_weak = self.client.get('/api/kam/feed/?signal=WEAK')
        self.assertEqual(res_weak.status_code, status.HTTP_200_OK)
        for it in res_weak.data["results"]:
            self.assertEqual(it["signal_strength"], "WEAK")

        # 4. POST /api/kam/feed/<pk>/read/
        item = B2BNewsFeedItem.objects.first()
        res_read = self.client.post(f'/api/kam/feed/{item.id}/read/', {'is_read': True})
        self.assertEqual(res_read.status_code, status.HTTP_200_OK)
        self.assertTrue(res_read.data["is_read"])

        # 5. POST /api/kam/feed/<pk>/save/
        res_save = self.client.post(f'/api/kam/feed/{item.id}/save/')
        self.assertEqual(res_save.status_code, status.HTTP_200_OK)

        # 6. POST /api/kam/feed/refresh/
        from unittest.mock import patch
        stats = {"updated_accounts": 0, "created_new_leads": 0, "total_jobs_fetched": 0,
                 "skipped_obsolete": 0, "errors": 0}
        with patch('ai_core.company_analysis.sync_service.OnboraAnalysisSyncService.sync_all_jobs', return_value=stats):
            res_refresh = self.client.post('/api/kam/feed/refresh/')
        self.assertEqual(res_refresh.status_code, status.HTTP_200_OK)

    def test_enterprise_specific_news_requires_recorded_sources(self):
        ent = Enterprise.objects.create(
            name='Kamoa-Kakula Mining Complex (Ivanhoe)',
            sector='Mines & Énergie',
            city='Kolwezi',
            assigned_kam=self.kam_user
        )
        res = self.client.get(f'/api/kam/accounts/{ent.id}/news/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 0)
        self.assertIn('results', res.data)
        self.assertEqual(res.data['results'], [])
        self.assertFalse(B2BNewsFeedItem.objects.filter(enterprise=ent).exists())


class NewsFeedFixtures:
    @classmethod
    def seed_sample_news(cls, user=None) -> int:
        """
        Alimente le fil d'actualité avec des signaux réalistes et contextuels :
        - Nouvelles de veille sur les comptes B2B existants (Signaux forts & faibles)
        - Nouveaux comptes détectés sur le net (Web Sourcing - Signaux forts & faibles)
        Scorés par le moteur Core AI CommercialSignalScorerEngine.
        """
        created_count = 0
        now = timezone.now()

        # Nettoyage préventif des anciens enregistrements d'exemple
        B2BNewsFeedItem.objects.all().delete()

        # 1. Comptes existants en portefeuille
        enterprises = list(Enterprise.objects.all()[:15])
        ent_by_name = {e.name.lower(): e for e in enterprises}

        portfolio_news = [
            {
                "company_hint": "rawbank",
                "fallback_name": "Rawbank RDC",
                "title": "Ouverture de 4 nouvelles agences et déploiement de guichets intelligents au Lualaba",
                "summary": "Le groupe bancaire accélère son extension dans la ceinture minière de Kolwezi avec l'inauguration de 4 agences modernes nécessitant une redondance télécoms et une connexion temps réel vers le Datacenter central de Kinshasa.",
                "source_name": "Presse Économique RDC",
                "source_url": "https://zoom-eco.net",
                "category": "EXPANSION",
                "priority": "HIGH",
                "commercial_angle": "Besoin immédiat en liaisons louées Fibre Dédiée 100 Mbps avec bascule automatique SD-WAN 4G/Satellite sur les 4 nouveaux sites de Kolwezi.",
                "recommended_action": "Contacter la Direction des Opérations Réseau pour proposer une offre groupée Fibre Pro + SD-WAN Managé.",
                "recommended_offer": "Fibre Dédiée Sécurisée & SD-WAN Inter-sites",
                "offset_hours": 2
            },
            {
                "company_hint": "tenke",
                "fallback_name": "Tenke Fungurume Mining",
                "title": "Nomination d'un nouveau Directeur des Systèmes d'Information (DSI) et audit cybersécurité",
                "summary": "M. Alain Kanza a été nommé DSI groupe. Sa feuille de route prioritaire inclut la modernisation du réseau industriel SCADA et le renforcement de la protection contre les ransomwares suite aux recommandations internationales.",
                "source_name": "LinkedIn Pro / Mining News",
                "source_url": "https://linkedin.com",
                "category": "MANAGEMENT",
                "priority": "HIGH",
                "commercial_angle": "Changement de gouvernance IT : le nouveau DSI réévalue systématiquement les contrats de connectivité et de sécurité managée (SOC).",
                "recommended_action": "Planifier un rendez-vous institutionnel de courtoisie pour présenter notre offre Cyber Défense et Audit Télécoms.",
                "recommended_offer": "Cyber SOC Managé & Pare-feu Nouvelle Génération",
                "offset_hours": 5
            },
            {
                "company_hint": "bracongo",
                "fallback_name": "Bracongo SA",
                "title": "Incident majeur sur la boucle réseau concurrente signalée sur les sites d'embouteillage de Limete",
                "summary": "Plusieurs interruptions de liaison ont été constatées chez l'opérateur historique cette semaine, ralentissant la chaîne de logistique et la synchronisation SAP de l'usine.",
                "source_name": "Veille Télécoms & Réseaux Sociaux",
                "source_url": "https://twitter.com",
                "category": "INCIDENT",
                "priority": "HIGH",
                "commercial_angle": "Forte insatisfaction opérationnelle client. Opportunité stratégique de positionner une liaison Fibre de secours Orange avec garantie de temps de rétablissement (GTR 2h).",
                "recommended_action": "Appeler le Directeur Technique pour lui proposer une démonstration de bascule instantanée sans coupure.",
                "recommended_offer": "Liaison de Secours Haute Disponibilité GTR 2h",
                "offset_hours": 9
            },
            {
                "company_hint": "equity",
                "fallback_name": "Equity BCDC",
                "title": "Migration Cloud hybride et centralisation des flux bancaires régionaux",
                "summary": "Equity BCDC prépare la migration de son infrastructure applicative vers un cloud privé interconnecté avec ses filiales en Afrique Centrale. Le projet requiert un backbone très haut débit.",
                "source_name": "Africa Tech Review",
                "source_url": "https://africatechreview.com",
                "category": "TECH_PROJECT",
                "priority": "MEDIUM",
                "commercial_angle": "Le passage au Cloud hybride nécessite une interconnexion directe (Direct Connect) à faible latence vers les datacenters neutres.",
                "recommended_action": "Transmettre une proposition de valeur Cloud Connect Orange Business.",
                "recommended_offer": "Cloud Direct Connect & Hébergement Datacenter",
                "offset_hours": 24
            },
            {
                "company_hint": "equity",
                "fallback_name": "Equity BCDC",
                "title": "Parrainage d'ateliers d'éducation financière et mécénat jeunesse à Kinshasa",
                "summary": "La fondation du groupe bancaire organise des séminaires d'initiation à la gestion de budget pour les étudiants universitaires à Limete et Matete.",
                "source_name": "Revue Société & Éducation",
                "source_url": "https://zoom-eco.net",
                "category": "MANAGEMENT",
                "priority": "NORMAL",
                "commercial_angle": "Veille institutionnelle : événement de notoriété et mécénat sans besoin en infrastructure télécoms immédiat.",
                "recommended_action": "Simple mention de courtoisie lors de la prochaine revue.",
                "recommended_offer": "Suivi relationnel",
                "offset_hours": 32
            },
            {
                "company_hint": "bollore",
                "fallback_name": "Africa Global Logistics (AGL RDC)",
                "title": "Extension de la plateforme logistique multimodale au terminal portuaire de Matadi",
                "summary": "Mise en service d'une nouvelle zone de dépotage sous douane de 15 000 m². Les terminaux mobiles de manutention et les caméras de vidéosurveillance nécessitent une couverture Wi-Fi Pro outdoor et fibre optique.",
                "source_name": "Journal Maritime & Transport",
                "source_url": "https://port-matadi.cd",
                "category": "EXPANSION",
                "priority": "MEDIUM",
                "commercial_angle": "Demande en réseau sans fil haute densité industriel et liaison Fibre 200 Mbps vers le siège de Kinshasa.",
                "recommended_action": "Proposer une étude de couverture Wi-Fi Pro Outdoor avec visite terrain conjointe.",
                "recommended_offer": "Wi-Fi Pro Industriel & Fibre Optique Dédiée",
                "offset_hours": 36
            },
            {
                "company_hint": "rawbank",
                "fallback_name": "Rawbank RDC",
                "title": "Publication du rapport annuel RSE et engagements environnementaux 2026",
                "summary": "Le rapport de responsabilité sociétale met en avant les initiatives de réduction de l'empreinte carbone et de soutien aux filières artisanales locales.",
                "source_name": "Presse Économique RDC",
                "source_url": "https://zoom-eco.net",
                "category": "MANAGEMENT",
                "priority": "NORMAL",
                "commercial_angle": "Veille d'image : pas de projet de connectivité ou d'équipement associé à cette publication.",
                "recommended_action": "Archiver dans la fiche documentaire du compte.",
                "recommended_offer": "Veille continue",
                "offset_hours": 46
            }
        ]

        for item_data in portfolio_news:
            ent = None
            for key, e in ent_by_name.items():
                if item_data["company_hint"] in key:
                    ent = e
                    break
            if not ent and enterprises:
                ent = enterprises[created_count % len(enterprises)]

            c_name = ent.name if ent else item_data["fallback_name"]
            c_sector = ent.sector if ent else "Finance & Banques"

            # Scoring Core AI
            scored = commercial_signal_scorer.score_news(
                title=item_data["title"],
                summary=item_data["summary"],
                category=item_data["category"],
                company_name=c_name,
                sector=c_sector,
                location=getattr(ent, 'location', 'Kinshasa'),
                is_web_discovery=False
            )

            pub_date = now - timezone.timedelta(hours=item_data["offset_hours"])
            B2BNewsFeedItem.objects.create(
                enterprise=ent,
                is_web_discovery=False,
                title=item_data["title"],
                summary=item_data["summary"],
                source_name=item_data["source_name"],
                source_url=item_data["source_url"],
                category=item_data["category"],
                priority=item_data["priority"],
                signal_strength=scored["signal_strength"],
                signal_score=scored["signal_score"],
                signal_rationale=scored["signal_rationale"],
                commercial_angle=item_data["commercial_angle"],
                recommended_action=item_data["recommended_action"],
                recommended_offer=item_data["recommended_offer"],
                published_at=pub_date,
            )
            created_count += 1

        # 2. Nouveaux comptes détectés sur le net (Web Sourcing / Nouveaux Leads)
        web_discovery_accounts = [
            {
                "company_name": "Katanga Mining Logix SARL",
                "website": "https://katangalogix.cd",
                "sector": "Mines & Logistique Lourde",
                "location": "Kolwezi (Lualaba)",
                "size": "50-100 salariés",
                "signals": ["Nouveau site web déployé", "Immatriculation RCCM récente (CD/KZI/2026)", "Offres d'emploi pour 12 ingénieurs logistiques"],
                "title": "Nouveau prestataire logistique minier immatriculé à Kolwezi avec flotte de 40 camions",
                "summary": "Détection d'une nouvelle entité logistique spécialisée dans le transport de concentrés de cuivre et cobalt entre Kolwezi et le corridor de Durban. La société vient de publier son portail d'appels d'offres en ligne.",
                "source_name": "Veille Registre RCCM & Web Sourcing",
                "source_url": "https://guichetunique.cd",
                "category": "NEW_ACCOUNT",
                "priority": "HIGH",
                "commercial_angle": "Nouveau compte B2B à fort potentiel non encore prospecté. Flotte connectée par télématique GPS et besoin critique de connectivité internet par satellite/4G sur les routes de transit.",
                "recommended_action": "Prendre contact immédiatement avec le Directeur Général pour proposer notre pack Flotte Connectée IoT + Fibre Bureau.",
                "recommended_offer": "Pack IoT Télématique Flotte & Fibre Pro",
                "offset_hours": 1
            },
            {
                "company_name": "CongoPay Gateway & Fintech",
                "website": "https://congopay.io",
                "sector": "Fintech & Paiements Numériques",
                "location": "Kinshasa (Gombe)",
                "size": "25 salariés",
                "signals": ["Levée de fonds d'amorçage de 1.8M$", "Agrément Banque Centrale obtenu", "Stack AWS + Cloudflare"],
                "title": "La fintech CongoPay lève 1,8 million USD pour son agrégateur de paiement multi-opérateurs",
                "summary": "La start-up kinoise spécialisée dans l'encaissement marchand pour le e-commerce vient de boucler son premier tour de table pour installer son hub technique à la Gombe et recruter son équipe de développeurs.",
                "source_name": "TechCabal / Presse Économique",
                "source_url": "https://techcabal.com",
                "category": "FINANCE",
                "priority": "HIGH",
                "commercial_angle": "Agrégateur de paiement : besoin impératif d'interconnexion directe aux API USSD/SMS Orange Money et de liens télécoms redondés haute sécurité.",
                "recommended_action": "Positionner Onbora comme partenaire télécoms & passerelle de paiement auprès des fondateurs.",
                "recommended_offer": "Liaison Bancaire Dédiée & Passerelle SMS/USSD",
                "offset_hours": 4
            },
            {
                "company_name": "Clinique Internationale du Fleuve (CIF)",
                "website": "https://clinique-fleuve.cd",
                "sector": "Santé & Hôpitaux Privés",
                "location": "Kinshasa (Ngaliema)",
                "size": "80 salariés",
                "signals": ["Travaux d'aménagement en phase finale", "Appel d'offres pour système PACS imagerie médicale", "Publication sur LinkedIn Recrutement"],
                "title": "Ouverture imminente d'un centre hospitalier privé de 60 lits à Ngaliema",
                "summary": "Le groupe médical CIF finalise les travaux d'un complexe hospitalier haut de gamme avec service d'urgences, imagerie par résonance magnétique (IRM) et télémédecine.",
                "source_name": "LinkedIn / Annonces Légales",
                "source_url": "https://linkedin.com",
                "category": "EXPANSION",
                "priority": "HIGH",
                "commercial_angle": "L'imagerie médicale dématérialisée (PACS) et la télémédecine requièrent une bande passante garantie et une continuité de service 24/7.",
                "recommended_action": "Contacter le Médecin Directeur pour présenter notre offre Santé Numérique & Fibre Symétrique.",
                "recommended_offer": "Fibre Pro Symétrique 100 Mbps & Téléphonie IP Centrex",
                "offset_hours": 7
            },
            {
                "company_name": "Cabinet Conseil Alpha SARL",
                "website": "https://alpha-conseil.cd",
                "sector": "Conseil & Stratégie Juridique",
                "location": "Kinshasa (Gombe)",
                "size": "15 salariés",
                "signals": ["Nouveau logo publié", "Refonte cosmétique du site vitrine", "Voeux institutionnels"],
                "title": "Le cabinet Alpha Conseil dévoile sa nouvelle identité graphique institutionnelle",
                "summary": "À l'occasion de ses cinq ans d'exercice, le cabinet juridique indépendant modernise son identité visuelle et sa charte graphique sans modification de son périmètre d'activité.",
                "source_name": "Veille Web Réseaux Pro",
                "source_url": "https://linkedin.com",
                "category": "MANAGEMENT",
                "priority": "NORMAL",
                "commercial_angle": "Refonte cosmétique d'image : pas d'extension de bureau ni de besoin d'infrastructure télécoms détecté.",
                "recommended_action": "Conserver en veille passive dans le vivier d'opportunités.",
                "recommended_offer": "Veille continue",
                "offset_hours": 15
            },
            {
                "company_name": "Lubumbashi Agro-Industries",
                "website": "https://lai-katanga.cd",
                "sector": "Agro-alimentaire & Minoterie",
                "location": "Lubumbashi (Annexe)",
                "size": "120 salariés",
                "signals": ["Importation d'équipements de meunerie industrielle", "Annonce dans la presse locale", "Début de recrutement de techniciens de maintenance"],
                "title": "Implantation d'une nouvelle unité industrielle de minoterie et de stockage de maïs",
                "summary": "Un consortium d'investisseurs régionaux démarre la construction d'une usine moderne de transformation de céréales d'une capacité de 200 tonnes par jour en périphérie de Lubumbashi.",
                "source_name": "Presse Régionale Katanga",
                "source_url": "https://katanga-business.com",
                "category": "NEW_ACCOUNT",
                "priority": "MEDIUM",
                "commercial_angle": "Site situé hors du coeur urbain : opportunité idéale de raccordement par faisceau hertzien ou fibre optique avec interphonie de site.",
                "recommended_action": "Effectuer une étude d'éligibilité radio/fibre pour formuler une offre préemptive avant la fin du chantier.",
                "recommended_offer": "Faisceau Hertzien Haute Capacité & PABX IP",
                "offset_hours": 18
            },
            {
                "company_name": "Kivu Data Hub SARL",
                "website": "https://kivudata.cd",
                "sector": "Technologies & Ingénierie Numérique",
                "location": "Goma (Nord-Kivu)",
                "size": "30 salariés",
                "signals": ["Partenariat avec des ONG internationales", "Lancement d'une plateforme SIG de cartographie", "Campagne de recrutement tech"],
                "title": "Création d'un centre d'ingénierie logicielle et d'analyse de données humanitaires à Goma",
                "summary": "Une société d'ingénierie vient d'ouvrir ses bureaux à Goma pour fournir des services d'analyse cartographique et de gestion de données de secours aux organisations humanitaires.",
                "source_name": "Veille Web Tech Afrique",
                "source_url": "https://tech-rdc.com",
                "category": "NEW_ACCOUNT",
                "priority": "MEDIUM",
                "commercial_angle": "Forte consommation de données cartographiques et échanges volumineux avec les sièges des ONG en Europe et aux États-Unis.",
                "recommended_action": "Proposer notre offre Satellite Très Haut Débit et VPN International sécurisé.",
                "recommended_offer": "Fibre Optique Goma & VPN International Sécurisé",
                "offset_hours": 30
            },
            {
                "company_name": "Goma Tech Community Hub",
                "website": "https://gomatech.cd",
                "sector": "Association & Communauté Tech",
                "location": "Goma (Nord-Kivu)",
                "size": "Bénévoles",
                "signals": ["Meetup informel", "Session de partage de code"],
                "title": "Organisation d'un meetup associatif entre passionnés de logiciels libres à Goma",
                "summary": "Un collectif de développeurs indépendants a réuni une vingtaine de participants pour un échange informel sur l'open source et les langages web.",
                "source_name": "Réseaux Sociaux Tech",
                "source_url": "https://twitter.com",
                "category": "MANAGEMENT",
                "priority": "NORMAL",
                "commercial_angle": "Événement associatif informel : pas de budget d'entreprise ni d'opportunité B2B identifiable.",
                "recommended_action": "Aucune action commerciale requise.",
                "recommended_offer": "Veille passive",
                "offset_hours": 40
            }
        ]

        for acc in web_discovery_accounts:
            scored = commercial_signal_scorer.score_news(
                title=acc["title"],
                summary=acc["summary"],
                category=acc["category"],
                company_name=acc["company_name"],
                sector=acc["sector"],
                location=acc["location"],
                is_web_discovery=True
            )

            pub_date = now - timezone.timedelta(hours=acc["offset_hours"])
            B2BNewsFeedItem.objects.create(
                enterprise=None,
                is_web_discovery=True,
                discovered_company_name=acc["company_name"],
                discovered_website=acc["website"],
                discovered_sector=acc["sector"],
                discovered_location=acc["location"],
                discovered_size=acc["size"],
                discovered_signals=acc["signals"],
                title=acc["title"],
                summary=acc["summary"],
                source_name=acc["source_name"],
                source_url=acc["source_url"],
                category=acc["category"],
                priority=acc["priority"],
                signal_strength=scored["signal_strength"],
                signal_score=scored["signal_score"],
                signal_rationale=scored["signal_rationale"],
                commercial_angle=acc["commercial_angle"],
                recommended_action=acc["recommended_action"],
                recommended_offer=acc["recommended_offer"],
                published_at=pub_date,
            )
            created_count += 1

        return created_count


class ResearchOnlyNewsTest(TestCase):
    def test_empty_enterprise_does_not_generate_news(self):
        enterprise = Enterprise.objects.create(name="Research only", sector="Mines", city="Kolwezi")
        self.assertEqual(B2BNewsFeedService.ensure_enterprise_news(enterprise.pk), [])
        self.assertEqual(B2BNewsFeedItem.objects.count(), 0)

    def test_sample_seeding_preserves_research(self):
        item = B2BNewsFeedItem.objects.create(title="Research result", summary="Supported fact", source_name="Onbora Analysis")
        self.assertEqual(B2BNewsFeedService.seed_sample_news(), 0)
        self.assertTrue(B2BNewsFeedItem.objects.filter(pk=item.pk).exists())


class NewsQualityCleanupTests(TestCase):
    def test_cleanup_preserves_leads_and_supports_preview(self):
        import io
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        bad = B2BNewsFeedItem.objects.create(title="Nos actualités", summary="Nos actualités")
        lead = B2BNewsFeedItem.objects.create(title="Services", category="NEW_ACCOUNT")
        good = B2BNewsFeedItem.objects.create(title="Une usine inaugure un nouveau site", summary="Une usine inaugure un nouveau site")
        duplicate = B2BNewsFeedItem.objects.create(title=good.title, summary=good.summary)
        call_command("clean_news_quality", stdout=io.StringIO())
        self.assertEqual(B2BNewsFeedItem.objects.count(), 4)
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / "backup.json"
            call_command("clean_news_quality", apply=True, backup=str(archive), stdout=io.StringIO())
            self.assertTrue(archive.exists())
        self.assertSetEqual(set(B2BNewsFeedItem.objects.values_list("pk", flat=True)), {lead.pk, good.pk})
