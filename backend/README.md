# Architecture Backend Onbora — Monolithe Modulaire

Le backend Onbora est un **Monolithe Modulaire Django** conçu pour offrir une haute vélocité, zéro latence inter-services et une robustesse transactionnelle avec Neon PostgreSQL.

---

## 1. Cartographie des Domaines Métier (Applications Django)

Les applications Django sont organisées par domaines métier étanches :

### Applications Métier Principales (Racine `backend/`)
* **`accounts/`** : Gestion des utilisateurs, RBAC (Client B2B, Commercial Terrain, KAM, Admin MSP), tokens d'authentification.
* **`catalog/`** : Catalogue de base des services MSP géré par l'administrateur.
* **`sales/`** : Module Prospection Terrain (détection de plaques géographiques, fiches prospects, mode visite dictaphone, qualification BANT).
* **`kam/`** : Espace Key Account Management (validation des opportunités qualifiées, enrichissement, dispatching, fiches de synthèse).
* **`discovery/`** : Chat entrant de qualification conversationnelle pour les clients B2B.
* **`twin/`** : Génération du Business Twin (comparatif Avant/Après de la maturité digitale).
* **`reporting/`** : Moteur d'événements de démonstration et métriques de suivi.
* **`training/`** : Espace d'adoption post-intégration des services (guides interactifs, FAQ, tutoriels).
* **`shared/`** : Utilitaires transverses, middleware de sécurité et connecteurs externes.
* **`onbora/`** : Configuration globale du projet Django (`settings.py`, `urls.py`, `wsgi.py`, `asgi.py`).

### Hub d'Intelligence Artificielle & Rapports Avancés (`backend/apps/`)
* **`apps/ai_core/`** : **Le Hub IA Onbora unifié**. Intègre in-process :
  * Moteur RAG TF-IDF (`rag_service.py`) sur le catalogue officiel Orange Business.
  * Les 5 moteurs d'action B2B : Pre-Call, Post-Call, Lead Scoring, Churn Radar, Sales Enrichment.
  * Outils d'exécution connectés à la base de données (`tools/crm_tools.py`).
  * Mémoire de session persistante PostgreSQL & boucle Human-in-the-Loop (`models.AISessionMemory`, `services/session_service.py`).
  * Endpoints REST DRF complets sous `/api/ai/` et `/api/v1/ai/`.
* **`apps/reports/`** : Moteur de génération et validation stricte Pydantic des rapports KAM et Business Twin (`models.GeneratedReport`).
* **`apps/workbench/` & `apps/api/`** : Bancs de test et prototypes d'évaluation d'inférence.

---

## 2. Ressources Statiques & Schémas IA

* **`contracts/`** : Spécifications JSON Schema (`*.schema.json`) des contrats d'échange de données.
* **`evals/`** : Jeux de données de test et benchmarks pour l'évaluation LLM (`cases.json`, `gemini-cases.json`).
* **`prompts/`** : Modèles Markdown de prompts d'extraction.
* **`catalog_ai/`** : Historique versionné du catalogue Orange Business et scripts de validation d'intake.

---

## 3. Endpoints de l'API IA (`/api/ai/`)

| Méthode | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/api/ai/health/` | Diagnostic de santé, modèle configuré et disponibilité RAG |
| `GET` | `/api/ai/tools/` | Liste des outils et connecteurs CRM disponibles pour l'IA |
| `POST` | `/api/ai/catalog/search/` | Recherche RAG multicritère avec pondération TF-IDF |
| `GET` | `/api/ai/catalog/service/<id>/` | Fiche détaillée d'un service officiel Orange Business |
| `POST` | `/api/ai/pre-call/` | Génération du dossier d'attaque avant rendez-vous client |
| `POST` | `/api/ai/post-call/` | Génération de l'email commercial, CRM payload et tâches |
| `POST` | `/api/ai/lead-scoring/` | Évaluation du prospect selon le barème stratégique Orange |
| `POST` | `/api/ai/churn-radar/` | Détection d'attrition et plan d'action rétention sous 48h |
| `POST` | `/api/ai/sales-enrichment/` | Hypothèses commerciales basées sur le scraping web |
| `POST` | `/api/ai/analyze/` | Analyse d'échanges, détection de besoin de validation humaine |
| `POST` | `/api/ai/validate/` | Enregistrement de la décision humaine (approved / rejected) |
| `GET` | `/api/ai/session/<id>/` | Consultation de l'historique et de la mémoire de session |

## Démonstration des portefeuilles KAM

`python manage.py seed_kam_portfolios` ajoute 16 comptes clairement identifiés comme démo à chaque KAM actif. `--kam kam1` permet de cibler un seul portefeuille. Les entreprises existantes sont conservées et les relances ne créent pas de doublons. Le seed alimente les quatre cas de fiche compte (churn seul, upsell seul, les deux, aucun), les renouvellements, les prochaines actions et les historiques du radar sans appeler l’IA externe. Il est également intégré à `seed_all` lorsque des KAM actifs existent.

Validation : `python manage.py test kam.test_seed_portfolios kam.test_churn_radar --noinput`.

## Comparatif KAM en local

`python manage.py seed_kam_comparison <id_A> <id_B>` prépare deux parcs hôteliers dans une base SQLite de développement. Les comptes doivent être distincts, sans liaison CRM et sans parc préexistant. Les profils utilisent les offres du catalogue Orange Business RDC. Les volumes de licences et de SIM sont des paramètres du jeu de données. Les prix et les dates de contrat restent vides.

Avant de réutiliser cette base avec des données de production, exécuter `python manage.py seed_kam_comparison <id_A> <id_B> --remove` dans l'environnement de développement. Le retrait cible les offres de cette commande et préserve les comptes et les offres saisies ou importées. L'intégration de production doit alimenter le parc via l'import CRM.

## Photos des nouveaux leads

Le worker `python manage.py run_lead_image_search --loop` recherche les images publiques des nouveaux leads avec SerpAPI. La clé `ONBORA_SERPAPI_API_KEY` se configure côté serveur. Chaque lead est recherché au plus une fois par tranche de 24 heures. Le worker utilise le plus bas des plafonds `ONBORA_SERVICE_CALLS_PER_DAY`, `ONBORA_WORKSPACE_CALLS_PER_DAY` et `ONBORA_CLIENT_CALLS_PER_DAY` pour ses appels d’images.

`python manage.py run_lead_image_search --lead <uuid>` permet de cibler un lead arrivé à échéance. Le serveur ASGI notifie les clients KAM authentifiés via `/ws/kam/lead-photos/`. En développement, démarrer le backend avec `python -m uvicorn onbora.asgi:application --port 8000` et le worker dans un processus distinct.
