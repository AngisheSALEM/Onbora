# Contexte Général du Projet Onbora

Dernière mise à jour : 28 décembre 2026

---

## 1. Description du Projet Onbora
Onbora est un copilote commercial B2B basé sur l’intelligence artificielle, conçu pour les fournisseurs de services managés (MSP) comme Orange Business. 

La plateforme aide le MSP à :
*   Mieux comprendre et qualifier ses prospects B2B ;
*   Préparer les commerciaux avant leurs visites ;
*   Assister les commerciaux pendant leurs échanges avec les entreprises ;
*   Générer automatiquement les rapports et documents commerciaux ;
*   Recommander les services potentiellement adaptés ;
*   Transmettre au KAM un dossier client structuré ;
*   Former le client après l’intégration des services réalisée par le MSP.

Onbora ne remplace ni le prospecteur, ni le KAM, ni le CRM, ni les équipes techniques. Il facilite leur travail et assure une continuité entre le premier contact avec une entreprise, la préparation commerciale, la transmission au KAM et l’adoption des services.

---

## 2. Problématique
Les MSP proposent de nombreux services B2B (connectivité, cloud, cybersécurité, outils collaboratifs, communication, paiements, solutions digitales, services managés). Les difficultés fréquentes incluent :
*   La complexité de compréhension des offres par les entreprises.
*   La difficulté pour les prospects d'identifier les services correspondants à leurs besoins.
*   Le temps passé par les commerciaux à rechercher des informations pré-visite.
*   La saisie manuelle et chronophage des comptes rendus et rapports.
*   La dispersion des informations de prospection.
*   La transmission de prospects mal qualifiés au KAM.
*   La répétition des besoins par le client face à de multiples interlocuteurs.
*   Le manque de personnalisation des propositions commerciales.
*   Les difficultés d'adoption des services post-installation par le client.

Onbora utilise l'IA pour collecter, structurer, résumer et transformer les informations en livrables exploitables.

---

## 3. Profils Utilisateurs
1.  **Client B2B** : Accède à Onbora via le site MSP, mini-app Maxit, portail client, widget ou lien direct. Il exprime son besoin dans une conversation fluide.
2.  **Prospecteur / Commercial terrain** : Utilise Onbora (Web Next.js & App Mobile Flutter) pour préparer ses visites (briefs), enregistrer et transcrire les échanges (dictaphone IA), et générer les rapports après-visite.
3.  **KAM (Key Account Manager)** : Reçoit les dossiers structurés par Onbora, valide les propositions commerciales et gère la relation client.
4.  **Administrateur MSP** : Configure le catalogue de services, les modèles de rapports, les règles métier et les indicateurs de suivi.

---

## 4. Les Rôles Majeurs d'Onbora
*   **Qualification Client (Entrant)** : Conversation de découverte -> structuration automatique du besoin -> recommandations préliminaires -> Audit du parc client -> Transmission au KAM.
*   **Assistance à la Prospection (Sortant)** :
    *   *Avant la visite* : Brief de préparation (pitch, questions clés, hypothèses).
    *   *Pendant la visite* : Prise de notes assistée, dictaphone vocal, détection de besoins, objections, services.
    *   *Après la visite* : Génération du rapport de visite, email de suivi, données CRM.
*   **Formation Post-Intégration** : Après installation technique par le MSP, Onbora aide le client à prendre en main les services (tutoriels, FAQ, guides d'adoption).

---

## 5. Gestion du Parc Installé & Synchronisation CRM
*(Note de cadrage : La fonctionnalité théorique « Business Twin » a été définitivement bannie de l'architecture. Elle est remplacée par la gestion concrète du parc d'offres installées et des enregistrements CRM centralisés).*

La qualification repose sur la réalité contractuelle et technique de l'entreprise :
```
Table CRM Centralisée (ex: Kaabu / Salesforce / Orange CRM)
       ↓ (Synchronisation & ForeignKey structurée)
Compte Entreprise B2B (Données de localisation, segmentation & contact)
       ↓
Parc d'Offres Installées (Services actifs, débits Mbps, licences, échéances, pannes)
       ↓
Moteur Churn Radar & Opportunités d'Upsell (Recommandations précises basées sur les manques du parc)
```

---

## 6. Architecture Fonctionnelle
```
[ Portail MSP ]   [ Mini-App Maxit ]   [ App Mobile Flutter ]   [ Interface Commercial ]   [ Interface KAM ]
                                                   ↓
                                           [ API Onbora ]
                                                   ↓
     [ Agent IA ] ↔ [ Catalogue Services ] ↔ [ Moteurs de Rapport / Churn Radar & Upsell / Formation ]
                                                   ↓
                              [ Table CRM & Parc d'Offres Installées ]
```

---

## 7. État Actuel du Projet et Roadmap

### Statut Général : Plateforme Web & Mobile Prête & Validée sur Render Cloud
> [!NOTE]
> La plateforme Onbora comprend désormais la web app Next.js 16, l'application mobile Flutter commerciale terrain, le backend Django REST hébergé sur Render, et un pipeline CI/CD automatisé GitHub Actions.

Les fichiers clés disponibles dans le dépôt :
*   Règles de travail : [vibe_rules.md](file:///C:/Users/Salem/Documents/projet/Onbora/vibe_rules.md)
*   Contexte global : [onbora_context.md](file:///C:/Users/Salem/Documents/projet/Onbora/onbora_context.md)
*   Architecture technique : [architecture.md](file:///C:/Users/Salem/Documents/projet/Onbora/architecture.md) & [architecture_eraser.txt](file:///C:/Users/Salem/Documents/projet/Onbora/architecture_eraser.txt)
*   Application mobile : `mobile/lib/` (Flutter MVVM)
*   Workflows métier :
    *   [workflow_client_b2b.md](file:///C:/Users/Salem/Documents/projet/Onbora/workflow_client_b2b.md) (Client B2B)
    *   [workflow_prospecteur.md](file:///C:/Users/Salem/Documents/projet/Onbora/workflow_prospecteur.md) (Prospecteur)
    *   [workflow_kam.md](file:///C:/Users/Salem/Documents/projet/Onbora/workflow_kam.md) (KAM)
    *   [workflow_ai.md](file:///C:/Users/Salem/Documents/projet/Onbora/workflow_ai.md) (Intégrations IA)

### Tableau de bord de la Roadmap

| Étape | Priorité | Description | Statut | Détails / Livrables |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Priorité 1** | Initialiser le projet | **Terminé** | Dépôt Git, Branches dev/main, Squelette Frontend Next.js & Backend Django, configuration Docker & env |
| 2 | **Priorité 2** | Créer les utilisateurs & rôles | **Terminé** | Modèle User étendu, API de login/register/me, scripts de seed, AuthContext Next.js, guards RBAC, dashboards (/client, /sales, /kam, /admin) |
| 3 | **Priorité 3** | Interface conversationnelle B2B | **Terminé** | Catalogue de services initialisé (seed), API Discovery, interface de chat client, tracker de profil temps réel, visualiseur Business Twin & Transmission KAM |
| 4 | **Priorité 4** | Espace KAM | **Terminé** | API de gestion des dossiers prospects, tableau de bord KAM (/kam), filtre par statut, assignation de dossier, édition de notes internes |
| 5 | **Priorité 5** | Espace Prospecteur Web & App Mobile | **Terminé** | Recherche & mock d'entreprises, brief de visite avec plan d'actions IA, enregistreur de visite (dictaphone commercial), rapport post-visite & transmission KAM |
| 6 | **Priorité 6** | Moteur de démo visuelle | **Terminé** | Composant BusinessTwinViewer interactif avec comparatifs Avant/Après et jauges d'impacts SVG dynamiques |
| 7 | **Priorité 7** | Application Mobile Flutter | **Terminé** | App mobile complète Flutter (`mobile/lib`) avec mode Clair/Sombre, squelettes Shimmer, recherche dédupliquée et dictaphone terrain |
| 8 | **Priorité 8** | Formation Post-Intégration | **Terminé** | Composant HelpDrawer partagé avec guides interactifs, FAQ et tutoriels contextuels |
| 9 | **Priorité 9** | Pipeline CI/CD GitHub Actions & Render | **Terminé** | Workflow `.github/workflows/ci.yml` (Node 20, Python 3.11), migrations idempotentes PostgreSQL (`0005_ensure_raw_conversation_data.py`), et déploiement Render |

---

## 8. Historique Récent des Modifications (Août 2026)

*   **Application Mobile Onbora Sales (Flutter)** :
    *   **Refonte UX & Suppression des Émojis** : Éradication complète de tous les émojis sur l'ensemble des vues mobile pour garantir un rendu sobre et ultra-professionnel.
    *   **Nettoyage du Dashboard** : Suppression du bloc météo (*Kinshasa • 29°C*) et du KPI arbitraire (*Pipeline RDC*). Simplification des termes (*"Rechercher un prospect"*).
    *   **Gestionnaire de Thème Clair / Sombre** : Ajout d'un sélecteur de thème dynamique dans l'onglet **Profil & Paramètres** ([`main_navigation_view.dart`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/ui/main_navigation_view.dart)) avec persistance `SharedPreferences` et résolution du bug de transition de police (`themeAnimationDuration: Duration.zero`).
    *   **Recherche de Prospects Parité Next.js** : La recherche vide renvoie désormais l'ensemble des comptes B2B cibles (*Rawbank, EquityBCDC, TFM, Clinique Ngaliema, Bracongo*) avec mode fallback résilient hors-ligne.
    *   **Squelettes Shimmer High-End** : Remplacement des spinners basiques par des squelettes de chargement animés Vercel/Stripe style ([`skeleton_loader.dart`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/ui/shared/skeleton_loader.dart)).

*   **Pipeline CI/CD (GitHub Actions)** :
    *   Mise à jour du runner vers **Node.js 20** ([`.github/workflows/ci.yml`](file:///C:/Users/Salem/Documents/projet/Onbora/.github/workflows/ci.yml)) pour la compatibilité avec Next.js 16 App Router.
    *   Ajustement du fichier [`backend/requirements.txt`](file:///C:/Users/Salem/Documents/projet/Onbora/backend/requirements.txt) (`django>=5.0.0,<6.0.0`).
    *   Validation à 100% des 36/36 tests unitaires Django et du build Next.js.

*   **Résolution des Contraintes de Base de Données Render (PostgreSQL)** :
    *   Création de la migration [`backend/kam/migrations/0005_ensure_raw_conversation_data.py`](file:///C:/Users/Salem/Documents/projet/Onbora/backend/kam/migrations/0005_ensure_raw_conversation_data.py) résolvant de manière idempotente l'absence des colonnes `raw_conversation_data` et levant les contraintes `NOT NULL` sur les anciennes colonnes héritées (`raw_qualification_data`) sur Render PostgreSQL.

*   **Refonte d'Architecture "Nested Apps Layout" & Core AI In-Process Unifié (Septembre 2026)** :
    *   **Conteneurisation `backend/apps/`** : 100% des applications Django regroupées sous `backend/apps/` (`accounts`, `sales`, `kam`, `discovery`, `ai_core`, `catalog`, `twin`, `training`, `reporting`, `workbench`, `api`) et ressources non-Python sous `backend/resources/` (`contracts`, `evals`, `prompts`, `catalog_ai`).
    *   **Moteur Core AI In-Process Haute Performance (`apps.ai_core`)** :
        *   RAG TF-IDF avec index inversé en RAM (< 2ms de latence) sur `offres_orange_b2b.json`.
        *   Registre d'outils B2B connectés directement à PostgreSQL Neon (`Enterprise`, `KAMVisitReport`).
        *   Mémoire de session persistante avec historique multi-tours et boucle Human-in-the-Loop (`AISessionMemory`, `AISessionService`).
        *   Endpoints DRF unifiés exposés sur `/api/ai/` et `/api/v1/ai/` (santé, recherche RAG, analyse de visite, validation HITL, sessions).
    *   **Éradication Intégrale de la Dette Technique (Zéro Défaut / Clean SoC)** :
        *   Résolution de l'ensemble des 16 alertes de dette technique (requêtes N+1 dans `sales/serializers.py` et déport des "Fat Views" dans `discovery`, `kam`, `sales`).
        *   Création de services découplés (`apps/kam/services/briefing_service.py`).
        *   Hook 2 (`scripts/verify_technical_debt.py --all`) validé à 100% sur 260 fichiers Python.
        *   Mise à jour des directives maîtresses [`agent.md`](file:///C:/Users/Salem/Documents/projet/Onbora/agent.md) et [`AGENTS.md`](file:///C:/Users/Salem/Documents/projet/Onbora/AGENTS.md).

---

*   **Intégration d'OpenAI Whisper Local & Dictaphone Vocal Découplé (Septembre 2026)** :
    *   **OpenAI Whisper Local 100% In-Process & Sans Clé API** :
        *   Mise en œuvre du service [`backend/apps/sales/whisper_service.py`](file:///C:/Users/Salem/Documents/projet/Onbora/backend/apps/sales/whisper_service.py) exploitant le paquet officiel `openai-whisper` en local (CPU/GPU) via PyTorch avec binaires `ffmpeg` automatiquement injectés par `imageio-ffmpeg`.
        *   Fonctionnement 100% autonome et gratuit : aucune clé API OpenAI n'est requise pour transcrire les fichiers et flux audio (fallback API disponible uniquement si spécifié).
        *   Optimisation du modèle sur CPU (`tiny`) pour une exécution ultra-rapide (2 à 3 secondes) et fermeture propre des descripteurs de fichiers temporaires sous Windows.
        *   Endpoint DRF dédié [`KamAudioTranscribeView`](file:///C:/Users/Salem/Documents/projet/Onbora/backend/apps/kam/views.py#L923) (`POST /api/kam/transcribe/`) avec `MultiPartParser`, `FormParser`, et permissions ouvertes pour un traitement audio stateless instantané.
    *   **Transcription en Direct & Double Canal (Web Next.js)** :
        *   Intégration de la reconnaissance vocale continue en direct (`webkitSpeechRecognition`) dans [`KamVocalVisitModal.tsx`](file:///C:/Users/Salem/Documents/projet/Onbora/frontend/src/components/kam/KamVocalVisitModal.tsx) et [`KamVoiceDebriefModal.tsx`](file:///C:/Users/Salem/Documents/projet/Onbora/frontend/src/components/kam/KamVoiceDebriefModal.tsx) : les mots s'affichent au fil de la parole avec fluidité.
        *   Élimination intégrale du jargon interne (« mots métiers ») remplacé par un indicateur de complétude ergonomique et compteur de mots transparent.
        *   Séparation nette entre la transcription vocale Whisper (canal 1) et les notes manuelles / puces rapides rédigées (canal 2) : aucune écrasement intempestif des notes.
        *   Fusion automatique côté frontend et backend : Core AI reçoit l'intégralité cumulée `[Transcription Vocale Whisper] + [Notes & Observations du KAM]`.
        *   Gestion robuste de `MediaRecorder` : synchronisation stricte du compteur avec le flux audio réel, évacuation forcée du buffer (`requestData()`), gestion des erreurs de permission micro dans le navigateur.
    *   **Éradication Complète des Hallucinations & Faux Besoins** :
        *   Suppression des phrases de fallback synthétiques.
        *   Détection de verbatim insuffisant (`is_insufficient_verbatim`) : renvoie un rapport neutre avec 0 faux besoins inventés si l'audio est trop bref ou consiste en une simple salutation.

*   **Consultation des Rapports de Visite Mobile & Backend Django (Septembre 2026)** :
    *   **Consultation Directe depuis l'Historique Mobile (Flutter)** :
        *   Liaison interactive de chaque élément de la liste dans [`VisitsHistoryScreen`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/app/modules/sales/screen/visits_history_screen.dart) avec retour haptique et icône chevron.
        *   Méthode dédiée `openVisitReportFromHistory` dans [`sales_controller.dart`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/app/modules/sales/controller/sales_controller.dart) chargeant le rapport complet et redirigeant sans rupture vers [`VisitReportDetailScreen`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/app/modules/sales/screen/visit_report_detail_screen.dart).
        *   Enrichissement des modèles [`VisitHistoryItem`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/app/modules/sales/model/visit_history_item.dart) et [`VisitReportModel`](file:///C:/Users/Salem/Documents/projet/Onbora/mobile/lib/app/modules/sales/model/visit_report_model.dart) (`reportId`, `enterpriseId`, `hasDossier`).
    *   **Endpoint de Détail de Rapport Dédié (DRF)** :
        *   Ajout de la vue [`VisitReportDetailView`](file:///C:/Users/Salem/Documents/projet/Onbora/backend/apps/sales/views.py) sur `GET /api/sales/visit-reports/<int:pk>/` avec contrôle des permissions et sérialisation complète.
        *   Support de filtre par `preparation_id` dans [`VisitReportCreateView`](file:///C:/Users/Salem/Documents/projet/Onbora/backend/apps/sales/views.py) et inclusion des identifiants clés dans la liste des visites.

*   **Optimisation Haute Performance Gemini & Élimination de la Dette de Latence (Octobre 2026)** :
    *   **Résolution de la Saturation Quota `gemini-3.8-flash`** : Migration vers le modèle `gemini-3.5-flash` (~2-3s de temps de réponse, sans quota restreint de 20 req/j).
    *   **Encadrement des Délais & Suppression des Retries Bloquants** : Injection de `http_options=types.HttpOptions(timeout=20_000, retry_options=types.HttpRetryOptions(attempts=1))` sur `BaseAIEngine` et `audio_transcription_service.py` pour éliminer le cumul de timeouts qui atteignait ~7 minutes lors des erreurs 503/429.
    *   **Cascade de Repli Réordonnée** : Priorité donnée à `gemini-3.5-flash` ➔ `gemini-3.5-flash-lite` (1.1s) ➔ `gemini-3.6-flash`, avant bascule automatique sur le fallback in-process déterministe.

*   **Synchronisation Dynamique de la Synthèse d'Entreprise & Double Canal de Besoins (Octobre 2026)** :
    *   **Mise à Jour Automatique Post-Visite** : Clôture du CR vocal connectée directement à `CommercialIntelligenceService.sync_briefing_after_visit` pour actualiser immédiatement la fiche `Enterprise` et le dossier `PreCallBriefing`.
    *   **Distinction Étanche Besoins Réels vs Besoins Anticipés** :
        *   *Besoins réels confirmés (Terrain)* : Extraits des `confirmed_needs` des derniers rapports de visite du KAM (ex. 130 machines en zone rurale, SMS client).
        *   *Besoins anticipés (Core AI)* : Déduits intelligemment par le moteur Core AI selon le secteur, la taille et le catalogue RAG Orange Business.
    *   **Restitution Sobre & Minimaliste (Next.js)** : Présentation des besoins sous forme de badges discrets intégrés au document Word-style sans émojis Unicode, conformément à DESIGN.md et à la palette 60-30-10.

---

## 10. Passerelle d'Échange de Données (CRM Kaabu & ArrowSphere)

Onbora agit comme **passerelle d'échange de données (Data Exchange Connector)** :
*   **GET (Kaabu)** : Lecture des données d'entreprises et SIREN.
*   **POST (Kaabu)** : Envoi des dossiers qualifiés, Business Twins et rapports.
*   **Webhook (ArrowSphere)** : Réception passive de la notification d'activation (`POST /api/v1/sales/integrations/arrowsphere/webhook/`) déverrouillant le module d'adoption.

---

## 11. Architecture Cible & Implémentation des 5 Epics (Septembre 2026)

L'alignement structurel du modèle DDD et l'implémentation complète des 5 epics de la cible Onbora sont déployés, validés et testés :
*   **Gouvernance & Répartition des Portefeuilles (Epic 1)** :
    *   PME et Grands Comptes sont exclusivement gérés par les équipes KAM (`AccountPortfolioAssignment`, `role='KAM'`).
    *   Le segment SOHO est opéré par les prestataires de services et commerciaux terrain sous supervision.
    *   L'application Mobile Flutter est partagée avec bascule dynamique de segment et d'expérience.
    *   Modélisation DDD : `AccountProjection` (idempotence CRM maître), `SourceObservation` (empreinte SHA-256 des déclarations), `Evidence` (pièces justificatives opposables) et `RelationshipCoverage` (cartographie multi-interlocuteurs avec détection déterministe du risque de mono-champion).
*   **Moteur de Qualification & Autonomie SOHO (Epic 2 - Option A)** :
    *   Pattern Strategy découplé (`SohoQualificationStrategy`, `PmeQualificationStrategy`, `KamQualificationStrategy`).
    *   **Autonomie SOHO Totale (Option A)** : Élimination de la bascule artificielle de complexité TPE vers KAM. Une TPE reste 100% SOHO, auditée et signée directement sur le terrain par le commercial/prestataire (Fibre Pro, TPE sécurisé, Box).
    *   Le dossier de transmission (`HandoffDossier`) reste réservé aux réassignations d'échelle PME vers Grands Comptes et aux arbitrages de secteur.
*   **Résilience Mobile Offline-First (Epic 3)** :
    *   Idempotence forte de bout en bout via en-tête `Idempotency-Key` (UUIDv4) gérée par `IdempotencyRecord` et `IdempotentVisitService` (détection des conflits de concurrence HTTP 409 et cache de réponse).
    *   Couche mobile Flutter autonome : `LocalCacheService` pour les données locales, `OutboxManager` avec persistance de file de commandes et `SyncService` pour le rejeu résilient avec backoff.
*   **Couche Anti-Corruption & Connecteur Contrôlé Dynamics 365 (Epic 4)** :
    *   Pattern Transactional Outbox avec `SyncOperation` garantissant le découplage asynchrone des flux CRM.
    *   Worker résilient (`DynamicsOutboxWorker`) avec verrouillage transactionnel `SELECT FOR UPDATE SKIP LOCKED`, ordonnancement temporel, gestion de backoff exponentiel et commande CLI `python manage.py run_outbox_worker [--once]`.
    *   Client Dataverse Azure AD OAuth2 avec résilience sur HTTP 429 et 503.
*   **Radar de Risque Explicable & Mémoire de Compte (Epic 5)** :
    *   `SignalRuleEvaluator` : moteur déterministe transparent avec citation des sources factuelles (Règle 1: échéance contrat J-180/120/90, Règle 2: alerte mono-champion, Règle 3: rupture de relation client > 60 jours sans contact).
    *   `AccountMemoryService` : registre immuable d'événements majeurs (`AccountMemoryEvent`: décisions, promesses, incidents SLA) et génération en un clic du dossier de passation (`Handover Pack`) pour sécuriser les rotations de KAMs.
*   **Contrôles de Qualité & Conformité** :
    *   25 tests unitaires et d'intégration Django Backend exécutés avec succès.
    *   Tests mobiles Flutter Outbox & Sync validés.
    *   Hook 1 (Conformité Charte Graphique & Zéro Émoji) : 100% conforme.
    *   Hook 2 (Architecture & Zéro Dette Technique) : 100% conforme sur l'intégralité du code.
    *   Règle Clean Canvas & Form Inputs (DESIGN.md §9 & agent.md Règle 7) : Zéro ligne de séparation sur les fonds/en-têtes (réservées aux tableaux `<thead>`/`<tbody>`), zéro double bordure sur les inputs et barres de recherche.

---

## 12. Fiche Technique Télécom & Synchronisation Dynamique Post-Visite (Octobre 2026)

*   **Synchronisation Automatique de la Synthèse d'Entreprise** :
    *   À l'issue de chaque visite KAM (`KamVisitReport`), la synthèse exécutive et les notes stratégiques de l'entreprise sont automatiquement synchronisées via `CommercialIntelligenceService.sync_briefing_after_visit`.
    *   Distinction sobre dans l'UI (`KamPreCallView`) entre les **Besoins réels confirmés (Terrain)** issus des comptes-rendus et les **Besoins anticipés (Core AI)** calculés selon le secteur et la maturité client.
*   **Système de Fiche Technique d'Installation pour Technicien Terrain** :
    *   **Analyse Core AI & Spécifications Structurées** : `UnifiedCoreAIEngine.generate_technical_sheet` analyse le contexte complet du compte (solutions recommandées, offres implantées, débits souscrits, besoins confirmés) et génère un dossier technique pour le déploiement sur site (référence, directives chantier, BOM matériel, plan d'adressage WAN/VLANs, protocole de recette). Repli déterministe résilient en cas d'indisponibilité LLM.
    *   **Endpoints API REST** :
        *   `GET /api/kam/pre-call/<account_id>/technical-specs/` : Consultation des spécifications techniques au format JSON.
        *   `POST /api/kam/pre-call/<account_id>/technical-specs/` : Régénération dynamique sur mesure via Core AI.
        *   `GET /api/kam/pre-call/<account_id>/technical-specs/pdf/` : Téléchargement du PDF haute fidélité ReportLab avec cadre de Procès-Verbal et émargement.
    *   **Expérience Utilisateur (Frontend Next.js)** :
        *   Bouton sobre et accessible **Fiche technique** intégré directement à côté de « Réactualiser » dans la section *Solutions recommandées*.
        *   Modal dédié [`KamTechnicalSheetModal.tsx`](file:///C:/Users/Salem/Documents/projet/Onbora/frontend/src/components/kam/KamTechnicalSheetModal.tsx) permettant la consultation par onglets (Chantier, BOM matériel, Adressage IP, Checklist) et le téléchargement direct du PDF via `downloadBlobAPI`.
    *   **Assurance Qualité & Conformité** :
        *   1051 tests automatisés Django réussis (dont tests d'intégration complets de l'endpoint et du flux binaire PDF).
        *   Hook 1 (Design & Zéro Émoji) et Hook 2 (Dette Technique & Architecture) validés à 100%.
        *   Compilation TypeScript (`npx tsc --noEmit`) avec zéro anomalie.


---

## 13. Fil d'Actualite B2B & Veille Web Sourcing KAM (Octobre 2026)

*   **Double Canal de Veille & Detection Proactive** :
    *   *Comptes B2B en portefeuille* (is_web_discovery=False) : Intelligence continue sur les comptes assignes au KAM (nominations DSI, ouvertures d'agences, incidents operateurs concurrents, migrations Cloud).
    *   *Nouveaux comptes detectes sur le net* (is_web_discovery=True) : Sourcing automatique de nouvelles entreprises B2B reperees sur le web (RCCM, presse eco, reseaux pro, offres d'emploi, levees de fonds).
    *   *Analyse d'impact commercial IA* : Declencheur de contact motive et recommandation d'offres ciblees Orange Business (Fibre Dediee, SD-WAN, Cyber SOC, IoT Telematique).
*   **Architecture Backend & Endpoints DRF (Clean SoC & Zero N+1)** :
    *   Modele B2BNewsFeedItem avec migration idempotente 0017_b2bnewsfeeditem.py.
    *   Service metier B2BNewsFeedService avec conversion atomique en portefeuille (convert_to_portfolio_account), gestion des favoris et requetes optimisees select_related('enterprise').
    *   Endpoints unifies exposes sous /api/kam/feed/ (consultation, rafraichissement, lecture, favori, conversion).
*   **Interface Next.js Conforme a DESIGN.md & Regle 60-30-10** :
    *   Vue interactive KamNewsFeedView.tsx accessible sur /kam/feed et integree au KamSidebar.tsx via Icons.Rss.
    *   Eradication totale des couleurs interdites (vert/emerald, jaune/amber, rouge) au profit des tokens stricts : Noir chaud #242124, Blanc craie #F6F5F2, Neutres zinc, et Accent Cobalt #4F6CE8.
    *   Specification complete des schemas d'echanges JSON consignee dans b2b_news_feed_formats.md.
*   **Assurance Qualite & Conformite** :
    *   6/6 tests unitaires et d'API reussis dans test_news_feed.py.
    *   Hook 1 (Charte Graphique, Zero Couleur Interdite & Zero Emoji) et Hook 2 (Dette Technique & Architecture) valides a 100%.
    *   Compilation TypeScript (npx tsc --noEmit) avec zero erreur.


---

## 14. Comparateur Sectoriel B2B : Priorit  Ce qui lui manque  & Matching Multi-Dimensionnel (Octobre 2026)

*   **Inversion de Priorit : Focus Absolu sur  Ce qui lui manque ** :
    *   La carte droite accompagnant le Radar des 6 Piliers affiche dsormais par dfaut ** Ce qui lui manque ** (dficits de bande passante par site, absence d'interconnexion SD-WAN, faiblesses cyberscurit, absence de lien de secours SPOF).
    *   Chaque dficit expose son niveau de priorit (Priorit 1 Critique, Priorit 2 leve, Priorit 3 Modre), son impact chiffr sur le score (ex: -25 pts sur la Connectivit), la solution Orange Business recommande (Fibre Ddie LSI, SD-WAN, Firewall Manag Fortinet) et un argumentaire commercial (Pitch KAM) copiable en un clic.
    *   Un switcher segment pur permet d'alterner entre Ce qui lui manque (dfaut) et O il se dmarque.
*   **Modlisation Multi-Dimensionnelle & Non-Linaire du Dimensionnement** :
    *   Le dimensionnement ne se rduit pas  une simple variable linaire, mais repose sur un espace vectoriel multi-critres :
        1. *Volume de Terminaux & Postes Informatiques* (chelle logarithmique ln(1 + postes)).
        2. *Dispersion Gographique & Nombre de Sites Distants* (chelle topologique ln(1 + sites)).
        3. *Densit Oprationnelle par Site* (postes/sites : distinction entre campus centralis dense et rseau distribu d'agences/usines).
        4. *Intensit de Bande Passante Requise* (intgrant le surcot de transit inter-sites).
        5. *chelle conomique* (chiffre d'affaires).
    *   Distance composite pondre (35% Postes, 30% Sites, 20% Densit/Topologie, 15% CA) identifiant fidlement le **Jumeau de Dimensionnement** (ex: Kamoa-Kakula Mining et Tenke Fungurume Mining  99% de ressemblance topologique).
    *   Slecteur d'entreprise affichant la proximit, le nombre de postes et le nombre de sites pour chaque pair du secteur.
*   **volutivit Organique des Donnes & Impact Dterministe** :
    *   Lorsque les informations sont actualises (enrichissement web / moteur de recherche, mises  jour terrain), la pnalit capacitaire recalcule ragit immdiatement : si les machines et sites augmentent sans monte en dbit, le ratio s'effondre, gnrant des lacunes critiques et ralignant automatiquement le jumeau vers un compte du palier suprieur.
    *   Suppression de tout bouton manuel artificiel de mise  jour dans l'en-tte de comparaison pour prserver un canvas pur, fluide et fidle aux flux rels.
*   **Assurance Qualité & Conformité** :
    *   4/4 tests automatisés validés dans backend/apps/kam/test_enterprise_comparison_sizing.py.
    *   Hook 1 (Charte Graphique, Zéro émoji, 60-30-10 & Zéro Couleur Interdite) validé à 100%.
    *   Hook 2 (Architecture, Vues Minces < 90 lignes & Zéro N+1) validé à 100%.
    *   Compilation TypeScript (npx tsc --noEmit) avec zéro erreur.

---

## 15. Sous-Système d'Embeddings, Recherche Vectorielle Sémantique & Veille Marché Web (Octobre 2026)

*   **Moteur Vectoriel In-Process & Comparaison Sémantique (`apps/ai_core/vector_search/`)** :
    *   **Architecture In-Process Haute Performance** : Service singleton `VectorSearchService` chargeant le dataset unifié de 1 207 documents (`backend/exports/vectorization/onbora_vectorization_full.jsonl`) en mémoire vive avec indexation cosinus (< 2ms de latence).
    *   **Double Moteur d'Embedding Hybride & Résilient** :
        *   *Google Gemini text-embedding-004* : Génération d'embeddings sémantiques 768 dimensions lorsque la clé API est active.
        *   *Fallback Déterministe 768D In-Process* : En cas d'indisponibilité réseau, de quota restreint ou en environnement de test, bascule transparente sur une vectorisation 768 dimensions normalisée L2 garantissant une comparabilité cosinus immédiate.
    *   **Résolution Flexible d'Identifiants** : Prise en charge universelle des identifiants (entiers `3495`, slugs `enterprise_3495` ou doc IDs complets `enterprise_profile_3495`).
    *   **Détection d'Opportunités d'Upsell / Cross-Sell (`find_upsell_candidates`)** : Détection automatique des pairs sectoriels ayant adopté des offres (Fibre Dédiée, SD-WAN, Microsoft 365, CyberSOC) absentes chez le compte cible.
*   **Moteur de Veille Économique B2B & Web Sourcing (`apps/ai_core/market_intel/`)** :
    *   **Collecteurs RSS Temps Réel** : Ingestion continue de flux économiques africains (*Zoom-Eco*, *Radio Okapi*, *Actualité CD*) avec filtrage contextuel et parsing de dates standardisé.
    *   **Enrichisseur d'Opportunités B2B** : Extraction structurée des entités (entreprise, secteur, taille estimée, type d'opportunité `NEW_PROSPECT`, `UPSELL`, `EXPANSION`) via Gemini et règles heuristiques locales.
    *   **Résolution Automatisée (`EnterpriseResolver`)** :
        *   *Comptes existants* : Rattachement automatique de signaux d'actualité (`is_web_discovery=False`) à la fiche `Enterprise` pour préparer les rendez-vous KAM.
        *   *Nouveaux comptes* : Création de fiches de découverte web (`is_web_discovery=True`) convertibles en un clic en comptes de portefeuille B2B formels.
*   **Endpoints DRF Dédiés & Commandes d'Automatisation** :
    *   `POST /api/ai/vector/search/` : Recherche sémantique universelle dans le catalogue, les comptes et les rapports de visite.
    *   `POST /api/ai/vector/similar-enterprises/` : Recherche de pairs et analyse comparative pour upselling.
    *   `POST /api/ai/vector/market-intel/discover/` : Déclenchement asynchrone de la détection de nouveaux prospects.
    *   `POST /api/ai/vector/reindex/` : Reconstruction et mise à jour de l'index vectoriel.
    *   Commandes Django : `python manage.py run_vector_ingest` et `python manage.py run_web_sourcing`.
    *   Actualisation dynamique KAM : `POST /api/kam/feed/refresh/` connecté directement au moteur de découverte.
*   **Assurance Qualité & Conformité** :
    *   12/12 tests unitaires validés dans `backend/apps/ai_core/test_vector_and_market_intel.py`.
    *   27/27 tests AI Core existants validés dans `backend/apps/ai_core/tests.py`.

---

## 16. Comptes rendus KAM issus des traces commerciales — 6 novembre 2026

Changement validé explicitement par l'utilisateur : le vocal n'est plus le passage
obligatoire des parcours KAM Web et mobile. Cette décision remplace les anciennes
descriptions centrées sur le dictaphone pour ces parcours, en conservant les rapports
historiques et les anciennes routes de compatibilité.

* **Collecte légère** : notes ou message de suivi collé, import du texte d'un PDF,
  DOCX ou fichier texte (5 Mo maximum), prochaine action facultative avec responsable
  et échéance. Les échanges ne sont pas récupérés automatiquement depuis les messageries.
* **Interface en cartes** : informations de rencontre, document et prochaine action ;
  disposition adaptative, surfaces neutres et CTA principal cobalt, sans cartes imbriquées.
* **Core AI unifié** : `generate_meeting_report` délègue au moteur spécialisé
  `apps.ai_core.meeting_report`. Les extractions s'appuient sur des passages présents
  dans les sources : points essentiels, besoins exprimés, objections, actions et décisions.
  Les propositions et retours avant-vente alimentent un périmètre proposé distinct des
  besoins confirmés. Des questions de suivi signalent les points restant à clarifier.
* **Brouillon puis validation** : compte rendu et email modifiables avant enregistrement.
  La préparation seule ne clôture pas la visite. Aucun email n'est envoyé automatiquement.
  Signature du brouillon, contrôle d'accès, enregistrement atomique et idempotence ;
  conservation des informations d'origine et de la validation dans le dossier.
* **Résilience** : extraction locale prudente lorsque l'inférence n'est pas disponible,
  conservation des notes sur l'appareil, absence de besoin inventé pour une note vide,
  et retour en haut du parcours mobile lors de la relecture ou d'une erreur.
* **Validation** : 19 tests backend ciblés, 12 tests du parcours mobile, build Web,
  ESLint ciblé, analyse Dart et hooks de conformité design/architecture réussis.
  Les appels fournisseur sont isolés dans les tests ; le rendu Web a été contrôlé
  dans le navigateur local.
    *   Hook 1 & Hook 2 validés à 100% (326 fichiers Python audités sans anomalie).

---

## 17. Film produit Onbora en motion design — 28 novembre 2026

Ajout validé explicitement par l'utilisateur. Premier film de présentation du produit,
réalisé hors du dépôt applicatif.

* **Livrable** : `C:\dev\onbora visuel et vidéo\teaser claude\Onbora-Film.mp4`, 88,8 s (version 8.1),
  1920 × 1080, 30 i/s, H.264 et AAC 320 kbit/s. Source éditable Remotion 4 dans
  `teaser claude\Projet Remotion` (mode d'emploi dans son `README.md`).
* **Récit en six temps** : accroche (notification « Rendez-vous dans 15 min », « Que savez-vous
  de ce client ? »), gag (« Tout est quelque part. »), problème (« Chercher. Recouper. Rédiger. »),
  pivot sur le logo et « Le copilote commercial B2B. », démonstration en trois chapitres
  **Détecter / Analyser / Agir**, puis bénéfice (« La recherche en amont. La relation entre vos
  mains. ») et fin « Mieux comprendre pour mieux servir. ».
* **Démonstration produit** : signaux détectés, portefeuille, fiche compte, comparatif sectoriel,
  « Ce qui lui manque » (interconnexion des dépôts, SD-WAN managé, pitch copié), préparation du
  rendez-vous, rendez-vous en présentiel, compte rendu préparé en brouillon à relire.
* **Interface reconstruite** d'après l'application Web (structure, vocabulaire, tokens de couleur)
  pour ne montrer aucun compte réel ni détail d'utilisateur. Les entreprises affichées sont les
  comptes fictifs de la landing page (Transports de Louise, Finance de Victor, Centre médical
  de Léa, Entreprise de Bernard).
* **Charte** : logos SVG officiels sans recoloration, ombre, déformation ni rotation ;
  SF Pro Display / Text ; aucun émoji, aucune icône Sparkles, aucune ombre colorée.
* **Appel à l'action** : « Demander une démo » et `onbora.io`, à confirmer tant que le site
  n'est pas en ligne (textes modifiables dans `src/timeline.ts`, objet `copy`).
* **Son** : musique « Raving Energy » de Kevin MacLeod (incompetech.com), licence CC BY 4.0,
  mention obligatoire dans toute diffusion ; bruitages Botanica v4 (licence commerciale à
  vérifier pour la publicité, liste dans `audio-source/sfx/sfx-credits.json`). Mix reproductible
  par `audio-source/mix.py` : −14 LUFS intégrés, crête vraie ≤ −1 dBTP.
* **Environnement local** : `.claude/launch.json` décrit la landing (port 5184), le backend
  (8001) et le frontend (3000) utilisés pour les captures ; la base SQLite locale a été
  restaurée à l'identique après les captures.
* **Version 2 (même jour, validée par l'utilisateur)** : musique conservée.
  * *QR code* : la carte de fin associe le bouton « Demander une démo » à un QR code vers
    `https://onbora.io` (matrice dans `src/qr.ts`, bibliothèque Python `qrcode`, correction M),
    décodé avec succès en 1080p et en 720p. Il mène à une page vide tant que le site n'est pas en ligne.
  * *Textes sonorisés* : chaque titre (accroche, gag, question, signature, « Détecter. »,
    bénéfice, slogan de fin) et l'apparition du QR code reçoivent un souffle granulaire Botanica
    calé sur le moment où la ligne devient lisible.
  * *Transitions retravaillées* : l'image de la fatigue se contracte jusqu'à devenir l'icône
    Onbora sur le drop ; l'icône s'ouvre sur la scène « Détecter » ; la ligne du compte devient
    la carte de la fiche ; panoramique vers « Agir » avec flou de mouvement horizontal ;
    correction de la bande noire au volet du compte rendu et du fond qui masquait la sortie
    de « Détecter ».
  * *Contrôle* : 1394 images 1080p30, −14,1 LUFS, crête vraie −2,1 dBTP.
* **Version 3 (même jour, validée par l'utilisateur)** : film porté à 60 s pour mettre en avant
  la découverte de nouveaux clients, force d'Onbora (base de connaissances sur les entreprises
  croisée avec les offres de l'utilisateur).
  * *Séquence « Découvrir »* (13,8 – 25,6 s), premier des quatre chapitres
    **Découvrir / Détecter / Analyser / Agir** : « Onbora fait la recherche et connaît les
    entreprises. » ; base de connaissances d'un point par entreprise et compteur
    « 1 000 prospects déjà analysés » (chiffre fourni par l'utilisateur, aucun autre chiffre
    ajouté) ; « Croisés avec vos offres. » avec choix de « SD-WAN managé » et mise en évidence
    des entreprises correspondantes ; la base devient l'écran « Nouveaux leads » (structure de
    `KamNewLeadCard`) et Transports de Louise est ajoutée au portefeuille.
  * *Raccords* : l'icône s'ouvre désormais sur « Découvrir » ; la carte de la base devient la
    fenêtre de l'application ; poussée verticale avec flou de mouvement vers « Détecter ».
  * *Son* : drop prolongé sur les mesures 100–119 de la musique ; bruitages Botanica dédiés
    (compteur, balayage de la base, croisement, cartes de leads, ajout au portefeuille, titres).
  * *Contrôle* : 1802 images 1080p30 (60,08 s), −14,2 LUFS, crête vraie −1,9 dBTP, QR code
    décodé à 1920, 1280 et 960 px de large.
* **Version 4 (même jour, validée par l'utilisateur)** : même durée (60 s).
  * *Base en croissance* : le compteur passe à « 1 000+ prospects déjà analysés », suivi de
    « Et ce nombre augmente chaque jour. » ; de nouvelles entreprises continuent de s'ajouter à la
    base à l'écran (rangée supplémentaire de points, en-tête « 1 000+ prospects »).
  * *Règle de variété demandée par l'utilisateur* : chaque style d'apparition de texte, de
    transition et d'animation d'élément sert au plus deux fois dans le film. Douze styles de texte
    (mots, lettres en cascade, mots frappés, surligneur, interlettrage, décodage, compteur à
    rouleaux, ligne masquée, puce dépliée, bascule 3D, ligne fendue, fondu balayé) ; nouvelles
    transitions : retournement 3D de la base vers « Nouveaux leads », zoom traversant d'« Agir »
    vers le bénéfice ; le pitch s'écrit en flux comme un texte généré. Tableau des usages dans le
    `README.md` du projet Remotion (section « Styles d'animation »).
  * *Son* : bruitages Botanica propres à chaque nouvel effet (décodage, bascules, retournement,
    ligne fendue, zoom, base qui grandit).
  * *Contrôle* : 1802 images 1080p30 (60,08 s), −14,2 LUFS, crête vraie −1,8 dBTP, QR code
    décodé à 1920, 1280 et 960 px de large.
* **Versions 5 à 7 (intermédiaires, conservées à côté du livrable)** : le film ne suit plus le
  produit écran par écran mais la proposition de valeur.
  * *Version 5* (`Onbora-Film-v5.mp4`, 60 s) : première version centrée sur la valeur, jugée trop
    rapide sur les moments importants.
  * *Version 6* (`Onbora-Film-v6.mp4`, 70 s, `Storyboard-valeur.md`) : même musique, plans tournés
    du dossier `video utile`, bruitages Botanica denses. Rythme et son préférés par l'utilisateur.
  * *Version 7* (`Onbora-Film-v7.mp4`, 84 s, `Storyboard-corporate.md`) : les douze phrases
    fournies par l'utilisateur, en « présentation » avec étiquettes de chapitre et musique
    « Inspired ». Rejetée le 1er décembre 2026 : image et son jugés trop sages.
* **Version 8 (1er décembre 2026, validée par l'utilisateur)** : 77 s, sans voix off. Les douze
  phrases de la version 7, dans le même ordre, avec le rythme, la musique et les bruitages de la
  version 6.
  * *Chiffre exact* : « Nous avons déjà analysé 16 938 entreprises sur Internet. » (chiffre donné
    par l'utilisateur ; « plus de » retiré puisqu'il est exact ; constante `COMPANIES`).
  * *Plans tournés* : les six clips du dossier `video utile`, chacun là où il raconte quelque
    chose : commercial et nouveaux clients (plan 1), recherche au poste (plan 2), commercial
    épuisé à 19:00 sous la page qui tombe (chute), client qui demande « Vous proposez aussi la
    cybersécurité ? » (plan 3), équipe qui prépare la visite (plan 12), poignée de main qui se
    replie en point bleu avant la spirale des 16 938 entreprises (plans 13–14).
  * *Mise en page* : aucune étiquette de chapitre, aucun rail d'étapes, rien dans les coins (logo
    compris) ; animations de texte variées (mots qui claquent sur le temps, qui tombent, qui
    montent, lignes masquées) ; mouvements de caméra sur le schéma des plans 6 à 10 ; fin sur fond
    sombre avec la devise, « Demander une démo » cliqué, QR code et `onbora.io`. Comptes fictifs
    affichés : Centre médical de Léa, Finance de Victor, Groupe scolaire de Nora, Entreprise de
    Bernard.
  * *Son* : « Raving Energy » montée sur une grille de 122 BPM (arrêt de bande à la chute, filtre
    qui s'ouvre jusqu'au drop sur le logo, coup final sur l'appel à l'action) ; 223 bruitages
    Botanica. Temps forts en battements dans `src/v8/times.ts`, mix reproductible par
    `audio-source/mix8.py`.
  * *Contrôle* : 77,01 s en 1080p30, −14,1 LUFS, crête −1,5 dBFS, image finale fixe sur les 4
    dernières secondes. Le mix n'a pas été écouté par l'agent (mesures et images uniquement).
* **Version 8.1 (1er décembre 2026, validée par l'utilisateur)** : 88,8 s. Même film que la
  version 8, rendu lisible après le retour « on n'arrive pas à lire les choses sur l'écran ». La
  version 8 (77 s) est conservée dans `Onbora-Film-v8.mp4`, ses sources dans
  `Projet Remotion\archives\v8.0`.
  * *Temps de lecture* : chaque phrase vise au moins 0,6 s + 1 s par 15 caractères. Une mesure de
    plus (≈ 2 s) pour les phrases 2, 3 et 4, trois temps de plus (≈ 1,5 s) pour 5a, 5b, 10 et 11.
    Les phrases 6 et 12 restent un peu justes (−0,2 s et −0,4 s).
  * *Un seul texte à la fois* : la phrase se pose avant le texte de droite ; les fenêtres du gag
    ne couvrent la phrase qu'une fois qu'elle a été lue. À droite, textes courts et grands (26 à
    36 px), caméra du schéma plus proche de la pièce active (× 1,12 à × 1,25). Retirés : la bulle
    « Vous proposez aussi la cybersécurité ? », l'étiquette « Votre client », les secteurs des
    cartes clients, les sources des contextes, les mois de la frise, le nom à côté de la spirale ;
    au plan 12, une seule question en grand (« Où en est votre dossier patient numérique ? ») et
    le rendez-vous « Visite sur site · Mardi 09:00 ».
  * *Son* : même musique et mêmes bruitages, recalés ; la partie légère commence une mesure plus
    tôt, le filtre dure une mesure de plus, et les mesures 100 à 131 sont jouées d'un seul tenant
    (aucune coupe ni répétition). Raccords à valider à l'oreille.
  * *Contrôle* : 88,81 s en 1080p30, −14,1 LUFS, crête −1,6 dBFS, image finale fixe à partir de
    85,5 s. Le mix n'a pas été écouté par l'agent (mesures et images uniquement).

* **Film face caméra v10.3 (18 décembre 2026, validé)** — Dans `teaser claude\Film v10 face camera`,
  `Onbora-Film-v10.3.mp4` dure 105,12 s en 1080p à 25 i/s. L'ouverture montre les trois dépôts de
  Transports de Louise et une horloge pendant « très chronophage ». Le schéma des besoins et la fiche
  reprennent cet exemple. Le comparatif sectoriel garde un cadre fixe et souligne l'écart sur le SD-WAN.
  Le film conserve la bande-son de la v10.2, nettoyée depuis les rushes avec reprise du premier « Onbora »
  et de la fin du mot « entreprises ». Sources dans `Projet Remotion/src/v103`, `tools/v103` et
  `audio-source/v102`. Les versions précédentes sont conservées.

---

## 18. Core AI V2 — plan validé et démarrage de l'étape 0 (27 décembre 2026)

Validation explicite de l'utilisateur : « Oui j'accepte, ajoute le plan à notre historique de contexte et commence l'étape 0. »

- **Plan de référence validé** : [PLAN_IMPLEMENTATION_CORE_AI_V2.md](PLAN_IMPLEMENTATION_CORE_AI_V2.md), établi à partir de `ONBORA_CORE_AI_V2_WORKFLOW (7).md` (version 1.0). Ses onze étapes, dépendances, critères de sortie G0–G10 et correspondances A01–A16 gouvernent l'exécution de la refonte.
- **Ordre retenu** : état initial et contrats → corrections P0 → dossier/preuves → ingestion → retrieval évalué → décision déterministe → orchestration/rendus → validation terrain/événements → veille/radar/analytics → pilote et bascule. La prédiction reste conditionnée à un historique mature et à une validation distincte.
- **Principes** : monolithe Django modulaire in-process, réutilisation des modèles existants, accès contrôlés, preuves attribuables, inconnues conservées, versions/idempotence/transactions et migration réversible. Les paramètres et mesures historiques du workflow ne sont pas présentés comme des mesures actuelles ou des seuils déjà validés.
- **Priorité active** : étape 0, inventaire et préparation des contrats. Démarrage autorisé ; G0 n'est pas encore franchi. Les changements fonctionnels, migrations de données et bascules des étapes suivantes ne sont pas réalisés par cette validation.
- **Suivi** : les résultats vérifiables de l'étape 0 sont consignés dans ses livrables ; toute admission ultérieure de résultats majeurs dans cet historique suit la règle 3 de `agent.md`.

### Constats initiaux de l'étape 0 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces constats à notre historique, corrige le problème de duplication des snapshots radar et continue l'étape 0. »

- **Livrables admis** : inventaire `docs/core-ai-v2/ETAPE_0_INVENTAIRE.md`, mesures locales `baseline-inventaire.json`, matrice `CONTRATS_ET_ACCES.md`, 15 contrats préparatoires et 24 cas de contrat FR/EN en attente de double revue. Lot initial poussé sur `dev` : `36072ed`.
- **Périmètre établi** : Onbora `9023e99` et dépôt Analysis `C:/Users/Salem/Documents/projet/onbora analysis api`, révision `8bf89d2`. Le fichier Analysis privé référencé localement contient 16 938 entreprises ; sa base par défaut contient 159 entreprises. Ces fichiers ne sont pas interchangeables et leur lecture ne prouve pas la configuration du serveur actif.
- **Mesures locales** : 131 jobs Onbora, dont 123 terminés : 11 appliqués, 112 sans faits acceptés ; huit autres jobs échoués avec `queue_expired`. Sur 121 profils de recherche, 26 contiennent des faits acceptés par le filtre existant. Six offres actives sans marqueur d'exclusion nécessitent un contrôle de provenance avant tout agrégat ; leur présence n'établit pas des ventes vérifiées.
- **Validation initiale** : 98 tests ciblés réussis ; suite complète de 1 391 tests avec un échec d'idempotence du seed, passant de 80 à 160 snapshots radar. Audits design (364 fichiers) et architecture (430 fichiers) réussis ; schéma préparatoire et dix assertions de contrat validés. Aucun score de précision commerciale n'en est déduit.
- **Suite autorisée** : corriger la duplication des snapshots et poursuivre les preuves techniques de l'étape 0. G0 reste ouvert : validation du périmètre MSP et des contrats, propriétaires, corpus annoté, restauration sur copie et confirmations d'exploitation encore nécessaires. Ces constats décrivent l'état initial, pas l'état après correction.

### Arbitrages de l'étape 0 — choix explicites de l'utilisateur

- **Hébergement métier retenu** : un seul MSP par instance, avec un code commun et un déploiement standardisé par MSP. Ce choix remplace le choix provisoire de plusieurs MSP dans la même instance, après demande d'avis et confirmation : « Oui, un seul MSP par instance ».
- **Portée** : une instance regroupe tous les utilisateurs et entreprises clientes de son MSP. Les données, fichiers, clés CRM, caches et workers restent propres à l'instance. Le contexte MSP est résolu côté serveur et ne se confond ni avec l'entreprise cliente ni avec le répertoire Dynamics. Aucun routage multi-MSP dans un même runtime n'est engagé.
- **Responsable de validation désigné** : l'assistant pour les choix techniques, les critères métier et l'exploitation, à la demande « toi ». Les décisions sont étayées par les contrôles réellement exécutés ; cette délégation ne transforme pas une revue unique en double annotation indépendante ni un contrôle local en validation de production.

### Résultats radar et restauration — admission validée le 28 décembre 2026

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique et continue l'étape 0. puis apres passe à l'etape un et des que tu finis l'etape 1 tu me reviens avec des resultats ».

- **Correctif admis** : `91e126a` sur `dev`. Les snapshots utilisent le même calendrier local pour la recherche et l'écriture ; le seed préserve les dates historiques lors des changements d'heure. Trois tests supplémentaires couvrent les frontières UTC/local et les changements d'heure.
- **Validation admise** : 22 tests ciblés et 1 394 tests backend réussis ; audits design/architecture réussis. Le contrôle local a trouvé 465 snapshots pour 465 couples compte/jour, sans donnée à supprimer.
- **Restauration admise** : exercice sur copies locales isolées, graphes de migrations cohérents, comptages Onbora conservés, suppression Analysis rejouée sans résurrection, service restauré maintenu en pause. Fichiers sources inchangés ; aucune validation de production déduite de ce contrôle.
- **Suite autorisée** : poursuivre l'étape 0 puis réaliser les corrections P0 de l'étape 1 et présenter les résultats à son issue. Les preuves métier et d'exploitation non encore établies restent explicitement suivies ; aucune double annotation indépendante ou mise en production n'est présumée.

### Résultats de l'étape 1 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique, lève les réserves restantes de l'étape 0 puis passe à l'étape 2. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `2f1eb14`, poussé sur `dev` ; bilan `docs/core-ai-v2/ETAPE_1_RESULTATS.md`. Montants/probabilités non établis conservés à `null`, admission commune, santé et signaux inconnus par défaut, accès renforcés, traces d'exécution et journal humain minimal.
- **Validation admise** : 1 421 tests backend et 18 tests Flutter réussis ; TypeScript, ESLint ciblé, build Web et audits design/architecture réussis. Sept migrations appliquées, inversées et réappliquées sur copies ; bases sources inchangées.
- **Limites admises** : livraison locale, aucune mise en production ; réserves G0 sur contrats complets, corpus indépendant et exploitation. Les tests ne prouvent pas la précision commerciale ou la disponibilité d'Analysis.
- **Suite autorisée** : traiter les réserves vérifiables de l'étape 0 et réaliser l'étape 2, puis présenter ses résultats. Les validations nécessitant une preuve indépendante ou un accès effectif restent explicites si elles ne peuvent être obtenues.

### Résultats de l'étape 2 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique et passe à l'étape 3. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `dd6a857` sur `dev`, dossier de compte versionné, documents et passages exacts, contrats typés, besoins/parc et versions d'offres, accès et références contrôlés, backfill relançable et protection des retraits par registre indépendant.
- **Preuves admises** : 1 456 tests backend réussis dont 35 nouveaux tests dossier ; audits et contrats validés. Sur copie : 1 341 dossiers, 7 052 enregistrements, rejeu sans doublon et sources inchangées. Lecture Analysis authentifiée vérifiée sur copie restaurée.
- **Réserves maintenues** : corpus de 180 cas préparé sans double annotation indépendante ; environnement de production non vérifié. Aucune bascule utilisateur ni validation de précision commerciale.
- **Suite autorisée** : étape 3, ingestion traçable, diagnostics et reprise bornée, puis présentation des résultats. Aucun passage automatique à l'étape 4.

### Résultats de l'étape 3 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique, installe l'extension Analysis et active le transport strict, puis passe à l'étape 4. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `fe2ba5a` sur `dev`, transport additif acquisition.v1, ingestion documentaire contrôlée, diagnostics et tentatives persistantes, rejeu borné sans nouvelle collecte.
- **Preuves admises** : 1 463 tests Core et 242 tests Analysis réussis ; migrations et restauration sur copies, sources inchangées. Audit de 180 jobs : 46 faits avec chaîne documentaire contre 87 par ancien filtre, sans mesure indépendante de précision.
- **Suite autorisée** : installer l'extension Analysis, activer le transport strict et réaliser l'étape 4. Réserves sur annotation indépendante et exploitation de production maintenues jusqu'à preuve ; aucun passage à l'étape 5 autorisé par cette demande.

### Résultats de l'étape 4 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique et passe à l'étape 5. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `87bddce` sur `dev`, recherche BM25 par dossier/version, corpus séparés, accès et références revalidés, budget de contexte et contre-preuves. Extension Analysis installée localement (`d6be37e`), transport strict configuré, route authentifiée vérifiée.
- **Preuves admises** : 1 474 tests réussis ; 1 341 index reconstruits sur copie sans doublon ; migrations et audits validés. Le benchmark technique FR/EN ne remplace pas le corpus métier indépendant.
- **Limites admises** : hybride désactivé faute de gain mesuré ; aucun déploiement ou redémarrage de production attesté. Les réserves G0 sur annotation et exploitation réelle subsistent.
- **Suite autorisée** : étape 5, qualification, éligibilité catalogue et décision déterministe ; présentation des résultats avant toute étape 6.

### Résultats de l'étape 5 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique et passe à l'étape 6. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `e46b902` sur `dev`, qualification/éligibilité déterministes, couverture et inconnues explicites, proposition conditionnée aux preuves et à une validation humaine liée aux versions.
- **Preuves admises** : 1 495 tests backend réussis, puis 21 tests ciblés après ajustements ; sur copie, 1 341 décisions sans doublon, toutes LEAD et aucune offre éligible inventée. Migration 0012 vérifiée sur copies et non appliquée à la base active dans ce lot.
- **Limites admises** : rendus V1 non basculés, précision indépendante et exploitation réelle non validées. Les règles catalogue manquantes restent inconnues.
- **Suite autorisée** : étape 6, orchestration, validation, traçabilité et convergence des restitutions ; retour avec résultats avant toute étape 7.

### Résultats de l'étape 6 — admission validée par l'utilisateur

Accord explicite : « Oui j'accepte, ajoute ces résultats à notre historique et passe à l'étape 7. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `30febb2` sur `dev`, orchestration bornée, restitution commune du dossier et de la décision, contrôle conservateur des assertions, registre AIRun, Web/Flutter/PDF et historique copilote par références.
- **Preuves admises** : 1 516 tests backend et 21 tests mobiles réussis, build et typage Web validés ; sur copie, 1 341 comptes/décisions et comparaison des cinq objectifs sur 20 comptes. Migrations 0012–0013 appliquées à la SQLite locale après sauvegarde, transport strict maintenu.
- **Réserves admises** : validation indépendante et production non établies ; 20 erreurs et deux avertissements historiques du lint Copilot inchangés. Les notes éditées restent des brouillons tant qu'elles ne sont pas publiées dans le dossier.
- **Suite autorisée** : étape 7, boucle terrain, diff validable, journal canonique et échanges CRM autorisés/idempotents ; retour avec résultats avant l'étape 8.

### Résultats de l'étape 7 — admission validée par l'utilisateur

Accord explicite : « Oui j’accepte, ajoute ces résultats à notre historique et passe à l’étape 8. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `deba770` sur `dev`, diff terrain attribué, validation atomique liée à la version du dossier, événements canoniques, échanges CRM explicitement autorisés et idempotents, réception passive authentifiée des activations et retrait des preuves dérivées.
- **Preuves admises** : 1 552 tests backend et 24 tests Flutter réussis ; typage, build Web et audits validés. Sur copie, deux tentatives de livraison ont produit une seule note distante ; migrations 0014–0015 inversées et réappliquées. Sources inchangées pendant les exercices ; migrations appliquées ensuite à la SQLite locale après sauvegardes séparées.
- **Limites admises** : aucun échange externe réel, worker démarré ou déploiement de production ; token d’activation non configuré et réception fermée. Corpus indépendant et exploitation réelle restent à valider. Restauration Analysis réussie en 64,053 s avec budget explicite de 180 s.
- **Suite autorisée** : étape 8, convergence veille/radar/comparatif/analytics et présentation des résultats ; aucune bascule en production de l’étape 9 autorisée par cette demande.

### Résultats de l’étape 8 — admission validée par l’utilisateur

Accord explicite : « Oui j’accepte, ajoute ces résultats à notre historique et passe à l’étape 9. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `c223719` sur `dev`, projections V2 communes, incidents racines dédupliqués, veille durable par compte avec budgets/reprise, notifications après commit, comparatif vérifié et agrégats canoniques anonymisés ; écran `/kam/intelligence` et contrats V1 conservés pour la transition.
- **Preuves admises** : 1 588 tests backend, dont 36 nouveaux tests G8, et 25 tests Flutter réussis ; typage/build Web, contrats et audits validés. Sur copie : 1 341 dossiers lus en sept requêtes, 121 comptes de portefeuille inscrits sans plafond global ni doublon ; aucun job de collecte démarré et couverture récente à 0 %, sans valeur positive inventée.
- **Migration admise** : 0016 appliquée/inversée/réappliquée sur copies, puis appliquée à la SQLite locale après sauvegarde privée ; cinq surfaces authentifiées répondant 200 sans créer de données G8, volumes historiques conservés et transport strict maintenu.
- **Limites admises** : aucun déploiement de production ni worker continu ; précision indépendante, revue KAM, charge et coûts réels non établis. Les résultats sur copie ne constituent pas un pilote de production.
- **Suite autorisée** : étape 9, préparation et vérification du pilote, comparaison V1/V2, bascule conditionnée aux gates, surveillance et retour arrière. Après avoir indiqué AWS, l’utilisateur remplace ce choix : « j’ai changé d’avis on va aller sur render ». Render est donc la nouvelle cible ; aucune preuve de déploiement actif sur cette cible n’est présumée. Accompagnement demandé : LOW. Aucun passage automatique à l’étape 10.

### Résultats de l’étape 9 — admission validée par l’utilisateur

Accord explicite : « Oui j’accepte, ajoute ces résultats à notre historique et passe à l’étape 10. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `3a48173` sur `dev`, contrôles de déploiement liés à la version et à la cohorte, permissions distinctes de lecture/acquisition/échange, comparaison V1/V2, surveillance, avis KAM et retour arrière sans suppression ; configuration Render et procédure de mise en service préparées.
- **Preuves admises** : 1 623 tests backend et 25 tests Flutter réussis, build/typage Web, contrats et audits validés. Sur copie : 1 341 dossiers/index rejoués sans doublon, 1 008 écarts de couverture V1/V2 à revoir et 333 sans divergence de classification ; données historiques et sources conservées, retour à `off` vérifié. Ces écarts ne sont pas autant d’erreurs métier établies.
- **Migration admise** : 0017 vérifiée sur copies et appliquée localement après sauvegarde privée, sans dérive ni migration en attente. Aucun pilote, avis KAM, worker continu, ressource ou déploiement Render créé artificiellement.
- **Réserves maintenues** : G9 reste bloqué ; dernière connexion Render non authentifiée, corpus indépendant non arbitré, pilote KAM et exploitation réelle non établis. L’admission du lot technique ne vaut pas validation d’une bascule de production.
- **Suite autorisée** : étape 10, indépendante du calendrier V2, définition de la cible et des fenêtres, dataset temporel, baselines et évaluation statistique. Publication de toute probabilité conditionnée à des preuves distinctes ; `conversion_probability` reste `null` tant que ces conditions ne sont pas satisfaites.

### Résultats de l’étape 10 — admission validée par l’utilisateur

Accord explicite : « Oui j’accepte, ajoute ces résultats à notre historique et continue pour lever les réserves restantes de G9 et G10. Reviens vers moi quand tu as terminé avec les résultats. »

- **Lot admis** : `a1d8c62` sur `dev`, protocole de prédiction à 90 jours, dataset temporel sourcé G2/G5/G7, partitions chronologiques purgées et comptes séparés, baselines fréquence/logistique, calibration, incertitude, dérive et vérification des artefacts privés. Aucun chargement de modèle dans les réponses métier.
- **Preuves admises** : 1 664 tests backend réussis, dont 41 nouveaux tests G10 ; contrats et audits validés, aucune migration ni dérive de schéma. Aucun changement ni nouvelle exécution Web/mobile pour ce lot backend.
- **Audit admis** : copie en lecture seule de 1 341 comptes, aucun événement commercial canonique ni revue terrain, partitions vides ; aucun entraînement métier ou gain statistique établi. Rejeu identique, sources et registre des retraits inchangés.
- **Réserves maintenues** : G10 bloqué faute d’historique mature et de validation métier/statistique distincte ; toutes les probabilités restent `null`. G9 conserve ses réserves d’accès Render, d’annotation indépendante, de pilote KAM et d’exploitation réelle. Aucun déploiement ou apprentissage automatique autorisé par une preuve absente.
- **Suite autorisée** : poursuivre la levée des réserves G9/G10 sur preuves réelles, sans fabriquer de revues, d’issues ou de résultats et sans contourner les jalons de mise en production.

### Reprise des réserves G9/G10 — admission validée par l’utilisateur

Accord explicite : « Oui j’accepte, ajoute ces résultats à notre historique et prépare le dispositif de données longitudinales pour débloquer G10. Continue aussi à lever les réserves de G9 et reviens avec les résultats. »

- **Lot admis** : `684f839` sur `dev`, contrôle explicite de l’incompatibilité entre conservation de 90 jours, maturité et fenêtres G10 ; contrôle de l’intégrité du dataset de référence ; préparation de deux grilles privées indépendantes à partir du corpus intact.
- **Preuves admises** : 1 679 tests backend réussis, dont 56 ciblés G10/revues ; contrats, schéma et audits validés. Copie locale de 1 341 comptes sans événement ni revue canonique, aucune migration en attente, sources et registre inchangés.
- **Réserves admises** : G9 reste bloqué, plugin Render présent mais non authentifié, relectures et pilote KAM réels absents. G10 exige un dispositif longitudinal autorisé et un nouveau calendrier compatible ; aucun entraînement, conservation prolongée ou résultat inventé. Probabilités toujours `null`.
- **Suite autorisée** : préparer le dispositif longitudinal G10 et poursuivre les preuves G9. La préparation ne vaut ni activation d’une nouvelle conservation, ni validation statistique, ni autorisation de bascule sans preuves.
