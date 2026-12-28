# Core AI V2 — étape 0 : inventaire vérifié

Statut : en cours ; livrables techniques initiaux disponibles ; G0 non franchi. Plan de référence : [plan validé](../../PLAN_IMPLEMENTATION_CORE_AI_V2.md). Le 27 décembre 2026, l'utilisateur a autorisé l'inscription du plan dans le contexte et le démarrage de cette étape.

Les mesures et résultats initiaux ci-dessous sont conservés comme référence historique. Pour les corrections et arbitrages du 28 décembre, voir [le suivi courant](SUIVI_ETAPE_0.md), notamment le correctif radar, les 1 394 tests réussis, l'exercice de restauration local et le choix d'un seul MSP par instance.

## 1. Périmètre et méthode

Lecture du code, des contrats et des migrations ; mesures SQLite par URI `mode=ro`, `PRAGMA query_only=ON` et transaction de lecture ; tests Django sur base dédiée avec fournisseur de test. Aucun job de recherche externe, changement fonctionnel, migration applicative ou déploiement lancé.

Les résultats agrégés sont dans [baseline-inventaire.json](baseline-inventaire.json). Ils portent sur des fichiers locaux explicitement choisis. Ils ne prouvent ni la configuration d'un processus déjà lancé, ni la parité avec une base distante. Aucune lecture de données cloud n'a été réalisée. Aucun contenu client, contact, URL privée ou secret n'est publié dans ces agrégats.

| Dépôt | Emplacement vérifié | Révision initiale | Branche / état initial |
|---|---|---|---|
| Onbora | `C:/Users/Salem/Documents/projet/Onbora` | `9023e99` | `dev`, propre avant ce lot ; le plan était ignoré par Git |
| Analysis retenu pour l'inventaire | `C:/Users/Salem/Documents/projet/onbora analysis api` | `8bf89d2` | `main`, propre |
| Autre copie Analysis repérée | `C:/Users/Salem/Documents/projet/analysis/onbora-analysis-api` | `73d8fa9` | Copie distincte, non retenue comme source de ce lot |

La première copie Analysis retrouvée ne correspondait pas à l'audit. La sélection a été corrigée après inventaire des répertoires voisins. Aucun de ces dépôts Analysis n'a été modifié. D'autres répertoires portant des noms proches existent ; leur rôle n'est pas présumé.

Le fichier `.env` Onbora indique une sélection SQLite par défaut et une URL Analysis locale sur le port 8001. Le fichier `.env` du dépôt Analysis retenu référence `private/collaborator-live.sqlite3`, mais `manage.py` n'y charge pas automatiquement dotenv : l'environnement réel du lanceur doit encore être confirmé. Les valeurs de secrets n'ont pas été exportées.

## 2. État des bases et mesures initiales

| Population locale | Mesure | Interprétation autorisée |
|---|---:|---|
| Comptes Onbora | 1 341 | Nombre de lignes, pas nombre de comptes qualifiés |
| Jobs Onbora | 131 : 123 terminés, 8 échoués | Les 8 erreurs portent le code `queue_expired` |
| Jobs terminés appliqués | 11/123, soit 8,94 % | Statut de l'ingestion existante |
| Jobs terminés sans faits acceptés | 112/123, soit 91,06 % | Besoin de diagnostic, pas preuve que toutes les sources sont mauvaises |
| Identité des 123 résultats | 101 `not_found`, 21 `probable`, 1 `ambiguous` | Signale un point d'investigation ; ne démontre pas seul la cause racine |
| Profils Onbora au format de recherche V2 | 121, dont 26 avec fait accepté | Population distincte des jobs |
| Tables `SourceObservation` / `Evidence` | 0 / 0 | Les preuves disponibles se trouvent principalement dans d'autres structures/payloads |
| Observations `AnalysisSignalObservation` | 116 | Ne pas les assimiler à des besoins confirmés |
| `CompanyProfileSnapshot` / `RecommendationRecord` / `AIExecution` | 2 / 1 / 2 | Persistance existante partielle, pas couverture générale |
| `AccountMemoryEvent` / `SectorOfferEvent` / imports Dynamics | 0 / 0 / 0 | Aucun historique de ces tables permettant une calibration locale |
| Offres installées enregistrées | 2 418 actives, dont 2 412 avec marqueur interne d'exclusion et 6 sans ce marqueur | Les 6 autres lignes ne sont pas, par cette seule absence, des contrats vérifiés |
| Registre Analysis `private/collaborator-live.sqlite3` | 16 938 entreprises, 461 jobs | Fichier référencé dans la configuration locale, activité du serveur non établie |
| Jobs Analysis de ce fichier | 441 terminés, 20 échoués | Tous pipelines confondus ; à stratifier |
| Pipelines publics terminés Analysis | 431 = 428 `public-ai-v1` + 3 `public-v1` | 34 résultats avec faits acceptables par l'adaptateur actuel ; aucune annotation de vérité terrain |
| Pipelines de corpus/contrat terminés Analysis | 10 = 4 `corpus-v1` + 6 `fixture-v1` | Exclus de l'interprétation métier des pipelines publics |
| Base `db.sqlite3` par défaut du même dépôt Analysis | 159 entreprises, 2 jobs | Un fichier différent, non interchangeable avec le fichier privé |

Les deux fichiers principaux passent `quick_check` et ne présentent aucune violation détectée par `foreign_key_check`. Les migrations des applications déjà présentes dans leur historique n'ont pas de fichier local non appliqué détecté. Ce contrôle ne couvre pas une application entièrement absente de l'historique ; la préparation des migrations devra aussi utiliser le graphe Django sur une copie isolée.

L'audit initial annonçait zéro offre active sans marqueur d'exclusion. La nouvelle lecture en trouve six : conserver cet écart et contrôler leur origine avant tout agrégat. La vérification complémentaire du 28 décembre établit que les six portent `provider=CONCURRENT` ; elles ne sont donc pas des ventes Orange enregistrées. Ce champ fournisseur ne prouve pas davantage la vérification de ces contrats. Aucune vente réelle n'est déduite de ces lignes.

Reproduction, depuis la racine Onbora, avec un nouveau nom de fichier de sortie :

```powershell
backend/venv/Scripts/python.exe scripts/audit_core_ai_v2_baseline.py --analysis-root "C:/Users/Salem/Documents/projet/onbora analysis api" --analysis-db "C:/Users/Salem/Documents/projet/onbora analysis api/private/collaborator-live.sqlite3" --output "backend/tmp/baseline-verification.json"
```

L'outil refuse d'écraser une sortie existante et n'initialise pas Django. Pour appliquer le filtre réellement présent sans importer les modèles ou leurs effets d'initialisation, il charge uniquement la fonction pure `supported_facts` depuis l'AST du fichier local de confiance. Le résultat mesure le filtre existant, pas la précision factuelle.

## 3. Modèles existants et décision de réutilisation proposée

Les décisions suivantes sont des propositions de conception pour revue G0, pas des migrations exécutées.

| Entité cible | Existant vérifié | Intervention proposée / écart |
|---|---|---|
| `CompanyIdentity` | `Enterprise`, `CrmAccountRecord`, `AccountProjection`, identifiants légaux et `source_ref` des imports | Adapter les identités stables, résoudre les homonymes et rendre le périmètre MSP explicite |
| `SourceDocument` | Documents durables dans Analysis ; sources JSON côté Core | Garder l'acquisition dans Analysis ; conserver côté Core les références/version/provenance nécessaires, avec politique de conservation |
| `EvidenceSpan` | `SourceObservation.excerpt_text`, `Evidence.observation`, passages JSON Analysis | Ajouter document/version, offsets ou référence de passage, attribution, langue et ACL ; ne pas assimiler l'état historique à une nouvelle preuve |
| `Observation` | `SourceObservation`, `Evidence`, `AnalysisSignalObservation`, `Fact` Pydantic | Prévoir un adaptateur de statuts et une projection canonique sans perdre les valeurs historiques ; dates d'effet, unité et contradictions à compléter |
| `CommercialSignal` | `AnalysisSignal`, runs, observations et revues ; `B2BNewsFeedItem` | Réconcilier par références stables ; supprimer la catégorie positive imposée par défaut |
| `Need` | `CompanyProfile.needs`, besoins dans rapports et intelligence commerciale | Statut et taxonomie dédiés ; confirmation reliée à la preuve client ou à une exigence fiable |
| `Offer` / `OfferVersion` | `ServiceCatalog`, catalogue JSON, `catalog_version` des recommandations | Unifier identité et version entre catalogues ; table d'alias maîtrisée ; exclusions/prérequis versionnés |
| `InstalledService` | `EnterpriseInstalledOffer`, lien `service` optionnel, statut de contrat et marqueur de provenance | Étendre la traçabilité/version et distinguer déclaré/vérifié ; traiter les noms libres et les six lignes à origine à contrôler |
| `Opportunity` | Champs de conversion `Enterprise`, dossiers et qualification | Définir le cycle de vente et les transitions documentées ; ne pas utiliser une conversion historique comme preuve automatique de signature |
| `DecisionRecord` | `RecommendationRecord` lié à une conversation et un profil | Réutiliser la persistance si possible ; ajouter portée compte/dossier, contre-preuves, éligibilité, politique, action et validation |
| `DossierSnapshot` | `CompanyProfileSnapshot` conversationnel, `PreCallBriefing`, `scraped_data` | Projection de compte commune à toutes les surfaces, version monotone et lectures autorisées |
| `CommercialEvent` | `AccountMemoryEvent`, `SectorOfferEvent`, événements de revue et outbox existantes | Étendre/projeter vers journal canonique idempotent ; identité externe, date de survenue, compensation et acteur |
| `EmbeddingRecord` | `AIVectorDocument`, JSONL, cache et vecteurs lexicaux 768D | Version de modèle/découpage/index, ACL, suppression et séparation des espaces vectoriels |
| `AIRun` | `AIExecution` lié à une conversation, compteurs et erreurs | Étendre/réutiliser pour couvrir tous parcours, politique/schéma, coût et état dégradé ; pas de table concurrente sans justification |

Sources : `backend/apps/{sales,kam,accounts,catalog}/models.py`, `backend/apps/ai_core/models.py`, `company_analysis/`, `contracts/`, `vector_search/` ; dépôt Analysis `research/models.py`.

## 4. Routes, consommateurs et traitements

La configuration `backend/onbora/urls.py` expose les mêmes applications sous `/api/` et `/api/v1/`. La version V2 fonctionnelle du Core n'exige pas de casser ces alias ; les évolutions doivent versionner les payloads et préserver une période de compatibilité.

| Groupe | Routes existantes à préserver / faire évoluer | Consommateurs ou traitement |
|---|---|---|
| Recherche | `POST /api/ai/research/enterprises/<id>/`, `GET /api/ai/research/jobs/<uuid>/` | `frontend/src/lib/companyResearch.ts`, dépôt KAM Flutter ; worker `run_company_research` |
| Catalogue | `/api/ai/catalog/search/`, `/api/ai/catalog/service/<id>/` | Préparation de visite Web, moteurs d'offres |
| Moteurs | `/api/ai/{pre-call,post-call,lead-scoring,churn-radar,sales-enrichment}/` | Façade `unified_engine.py`, consommateurs indirects KAM/Sales |
| Mémoire/HITL | `/api/ai/analyze/`, `/api/ai/validate/`, `/api/ai/session/<id>/` | `CopilotChatView.tsx`, services de session |
| Vectoriel/veille | `/api/ai/vector/search/`, `similar-enterprises/`, `market-intel/discover/`, `market-intel/jobs/<uuid>/`, `reindex/` | Copilote, comparatif, sourcing ; tâches persistantes |
| Transcription | `/api/ai/transcribe/`, `/api/kam/transcribe/` | Modalités vocales Web et parcours Flutter |
| Scoring KAM | `/api/kam/lead-scoring/` | `KamLeadScoringView.tsx` exige actuellement `HIGH/MEDIUM/LOW`, libellé Flutter à faire évoluer avec le contrat nullable |
| Sectoriel | Vue `SectorAnalyticsView`, routes de `kam/urls.py` | Backend existant ; page `sector-analysis/page.tsx` alimentée directement par `sectorAnalyticsPreview.ts` |
| Analysis | `/api/v2/research-jobs`, lecture/annulation par ID ; `/api/v2/companies` et sous-routes | Client serveur-à-serveur `company_analysis/http_client.py`, registre et import snapshot |

`backend/start_services.py` décrit le serveur et cinq workers : `run_ai_jobs`, `run_company_research --loop`, `run_dynamics_imports`, `run_lead_image_search --loop`, `run_lead_offer_analysis --loop`. Analysis possède `run_research_worker --loop` et la purge périodique. Ce sont des commandes décrites dans le dépôt ; leur présence en code ne prouve pas qu'elles tournent actuellement.

Le dépôt décrit Render, Docker et PostgreSQL possible. Les fichiers de déploiement ne suffisent pas à certifier l'infrastructure active. À G0 : confirmer le lanceur effectif, l'environnement cible, le stockage, les budgets et le responsable d'exploitation. Aucun choix de nouveau fournisseur ou stockage n'est engagé.

## 5. Accès et risques à traiter en priorité

La matrice détaillée est dans [CONTRATS_ET_ACCES.md](CONTRATS_ET_ACCES.md). Constats essentiels :

- `visible_enterprises()` filtre affectations directes et portefeuilles ; directions/supervision ont des périmètres plus larges, administrateurs tous les comptes de l'instance.
- Les routes de recherche contrôlent visibilité du compte et propriétaire du job ; les routes vectorielles utilisent un filtre documentaire et la réindexation exige l'administration.
- Les deux routes de transcription ont `AllowAny`. L'endpoint IA limite la taille à 25 Mo ; cela ne constitue pas un contrôle de rôle, de coût ou de consentement.
- Catalogue, santé et liste d'outils sont publics au niveau des permissions déclarées ; décider explicitement ce qui doit rester public et limiter les métadonnées exposées.
- Les cinq moteurs IA exigent une authentification mais leur vue ne résout pas un compte canonique autorisé avant de traiter le payload. Auditer les outils/services appelés ; l'absence de cette résolution dans la vue ne démontre pas à elle seule une fuite effective.
- Les modèles métier ne portent pas de périmètre MSP explicite commun. `DynamicsConnection.tenant_id` désigne la connexion au répertoire Dynamics et ne prouve pas une isolation métier multi-MSP. Analysis a `Workspace` et `ClientIdentity` : leur correspondance avec Onbora est à définir.
- `sector_accounts()` filtre par KAM dans un cas et élargit sinon, en s'appuyant sur la permission de la vue. Tester les directions et rôles non attendus avant réutilisation par d'autres services.

Autres écarts vérifiés pour le backlog P0 : budget fabriqué dans deux chemins `unified_engine.py`, valeurs par défaut économiques/effectifs/sites/connectivité dans `Enterprise`, catégorie `EXPANSION` imposée à une partie des actualités ingérées, probabilité catégorielle non nullable, page sectorielle indépendante des événements backend.

Une migration ne doit pas effacer toutes les valeurs égales aux anciens defaults : certaines peuvent être légitimes. Reconstituer la provenance et conserver l'incertitude lorsqu'elle ne peut être établie.

## 6. Tests de référence

Environnement mesuré : Python 3.14.6, Django 5.2.14, Pydantic 2.13.4. La CI décrit Python 3.11 et Node 20 ; le résultat local ne valide pas cette matrice à lui seul.

| Vérification | Résultat |
|---|---|
| Suite complète Onbora, profil `onbora.test_settings` | 1 391 tests exécutés, 1 échec, 0 erreur ; 33,911 s |
| Suites ciblées de l'audit initial | 98 tests réussis, 3,200 s |
| Contrat Research V2 embarqué / export Analysis | Égalité structurelle, empreintes identiques dans le rapport |
| Schéma Core V2 préparatoire | JSON Schema Draft 2020-12 valide ; 15 définitions |
| Cas de contrat préparatoire | 10 assertions positives/négatives réussies ; détails dans `contract-validation.json` |
| Audit architectural complet | 430 fichiers Python examinés ; aucune anomalie signalée par le hook existant |
| Audit design complet | 364 fichiers examinés ; aucune violation signalée par le hook existant |
| Outil d'inventaire | Sur base isolée : octets source inchangés, lecture seule, agrégat attendu et absence de texte privé dans la sortie |

Échec initial à conserver : `apps.kam.test_seed_portfolios.KamPortfolioSeedTests.test_seed_is_idempotent_and_preserves_existing_accounts`. Le second seed conserve 17 comptes et 16 rapports mais passe de 80 à 160 snapshots radar. Le lot n'ayant modifié aucun code applicatif avant ces tests, cet échec constitue l'état de référence observé ; sa cause précise reste à établir. Ticket G0-B01, à résoudre avant validation complète et bascule, sans masquer le test.

Les tests ont été lancés depuis `backend/`, sur une base de test dédiée, avec fournisseur `fake`, clés fournisseur vides et blocage des connexions non-loopback dans le lanceur local. Les serveurs HTTP de test locaux restent autorisés. Journaux privés : `backend/tmp/core_ai_v2_baseline_tests.log` et `core_ai_v2_targeted_tests.log`. Ils ne sont pas versionnés. La suite Analysis complète, les builds Web/mobile, les performances et la qualité commerciale n'ont pas été évalués dans ce lot d'inventaire.

Commandes des suites de référence (le lanceur local ajoute les protections décrites) :

```powershell
# Depuis backend/, avec l'environnement de test hors ligne
venv/Scripts/python.exe manage.py test --settings=onbora.test_settings --noinput
venv/Scripts/python.exe manage.py test apps.ai_core.test_company_research apps.ai_core.test_news_analysis kam.test_lead_offer_analysis kam.test_sector_analytics kam.test_comparison_unknown apps.ai_core.test_hardening apps.ai_core.test_account_context kam.test_churn_radar kam.test_comparison_identity kam.test_display_priority --settings=onbora.test_settings --noinput
```

## 7. Préparation migration, conservation et retour arrière

- Avant migration : confirmer la base réellement desservie ; créer une sauvegarde cohérente SQLite avec l'API backup, ou utiliser la procédure adaptée au stockage cible confirmé. Ne pas copier à chaud un fichier SQLite en ignorant ses journaux.
- Analysis dispose de `backup_research`, `restore_research` et `research/recovery.py` : destination neuve, manifeste, empreinte, contrôles d'intégrité et registre de suppression indépendant. Confirmer le nom et les options via la commande d'aide avant exécution.
- Éprouver restauration et graphe de migrations sur une destination neuve isolée, sans démarrer de worker/serveur ni appels fournisseur. Ne jamais restaurer un ancien registre de suppression à la place du registre courant.
- Migrations V2 additives ; backfill par lots relançable ; garder les statuts historiques et corrections humaines. La double lecture compare les projections ; pas de double écriture indépendante sans transaction/outbox.
- Flags de lecture/index/décision séparés ; repli sur le dernier dossier autorisé et le rendu déterministe. Les corrections de sécurité et de provenance ne sont jamais désactivées par rollback.
- Définir avant collecte supplémentaire : finalité, données nécessaires, accès au brut, délais par type de donnée, consentement de transcription, suppression des sources/index/caches, traces et export. Aucune durée juridique n'est inventée ici.

Aucune sauvegarde applicative ni restauration complète n'a été exécutée pour ce lot ; la procédure et ses contrôles sont identifiés, leur exercice reste à faire avant toute migration.

## 8. Évaluation métier et décisions d'architecture

Le fichier `evaluation-cases.initial.jsonl` contient 24 cas de contrat FR/EN couvrant identité, accès, sources, contradictions, fraîcheur, besoins, catalogue, éligibilité, finance, post-call, événements et injections. Ils sont tous `pending_double_review` et ne constituent pas un benchmark métier annoté.

Objectif proposé : 180 requêtes/décisions indépendantes, 12 strates de 15, réparties par langue/secteur/manques et contre-exemples. Deux annotateurs, arbitrage et mesure d'accord. Fixer les comptes/documents autorisés et les splits par compte/source avant réglage ; conserver un test indépendant. Les traductions d'un même cas restent dans le même split. Les 24 cas initiaux servent à préparer la grille ; ils ne remplacent pas les 180 cas à constituer.

| Décision | Proposition | Statut |
|---|---|---|
| ADR-01 : architecture | Conserver monolithe Django et acquisition Analysis ; pas de nouveau microservice | Principe du plan validé ; détails à revoir |
| ADR-02 : dossier | Projection de compte commune, réutilisation des tables par adaptateurs | Proposition technique |
| ADR-03 : isolation | Un seul MSP par instance ; `scope_id` = contexte stable de l'installation résolu côté serveur | Choix explicite utilisateur confirmé le 28 décembre ; câblage futur à contrôler |
| ADR-04 : retrieval | Baseline lexicale mesurée ; BM25/dense/hybride uniquement après benchmark | Plan validé ; fournisseur/index à choisir sur résultats |
| ADR-05 : exécution | Jobs persistants et orchestrateur statique ; budgets/deadlines par demande | Détails et budget à valider |
| ADR-06 : migration | Additif, backfill relançable, lecture comparée et rollback | Exercice local sur copies réussi le 28 décembre ; ne valide pas la production |
| ADR-07 : données | Conservation, fournisseurs autorisés, accès au brut et consentement | Validation métier/exploitation nécessaire |

Les cibles 95 %, délais p95, poids, TTL et seuils du workflow restent des objectifs initiaux proposés. Aucun résultat de précision, coût, latence ou certification n'est déclaré à partir de cet inventaire.

## 9. Suivi G0 et travaux restants

| ID | Critère / action | État |
|---|---|---|
| G0-01 | Révisions, code et dépôt Analysis retrouvés ; pas de modification Analysis | Réalisé |
| G0-02 | Modèles, routes, consommateurs, jobs, contrats et migrations inventoriés | Réalisé ; historique et graphe vérifiés sur copies isolées le 28 décembre |
| G0-03 | Mesures locales reproductibles, populations séparées et confidentialité | Réalisé ; six offres attribuées à `CONCURRENT`, provenance contractuelle non établie |
| G0-04 | Contrats communs préparés et validation syntaxique | Réalisé comme draft ; revue des invariants et validation métier requises |
| G0-05 | Matrice d'accès, conservation et correspondance MSP/Workspace approuvées | Mono-MSP par instance confirmé ; conservation et correspondance effective Analysis à finaliser |
| G0-06 | Propriétaires technique, métier/KAM, annotation et exploitation nommés | Assistant désigné pour technique/métier/exploitation ; double revue indépendante du corpus non réalisée |
| G0-07 | Jeu 150–300 cas doublement annotés et splits indépendants | Non réalisé ; 24 cas de contrat préparatoires disponibles |
| G0-08 | Sauvegarde/restauration définies avant migration | Exercice local réussi, suppression rejouée sans résurrection ; stockage cible et reprise de production non établis |
| G0-09 | Infrastructure/lanceur effectifs, coûts et politique fournisseur confirmés | À confirmer ; aucun inventaire cloud exécuté |
| G0-B01 | Échec d'idempotence du seed radar, isoler la cause et corriger | Corrigé ; trois tests de calendrier ajoutés ; suite complète de 1 394 tests réussie |

**Décision de sortie : G0 non franchi.** Ne pas lancer l'étape 1 en la présentant comme autorisée par un G0 terminé. Le prochain travail consiste à résoudre les validations et preuves manquantes ci-dessus, puis à faire admettre les résultats majeurs dans le contexte selon `agent.md`.
