# Plan d'implémentation Core AI V2 — Onbora

Statut au 29 décembre 2026 : étapes 1–8 livrées localement et résultats techniques des étapes 9/10 et de leur reprise admis par l’utilisateur. Render est la cible retenue. **G9 reste bloqué** : connexion non authentifiée, annotations indépendantes, pilote KAM et exploitation réelle manquants. **G10 reste bloqué pour la prédiction** : dispositif longitudinal désormais préparé, collecte désactivée et politique structurée proposée à approuver ; aucune donnée mature ni validation statistique réelle. Aucun déploiement, worker continu, échange réel ou apprentissage métier déclenché ; probabilités `null`. Voir [le résultat courant](docs/core-ai-v2/G10_LONGITUDINAL_RESULTATS.md), [le dispositif](docs/core-ai-v2/DISPOSITIF_LONGITUDINAL_G10.md), [le protocole](docs/core-ai-v2/PROTOCOLE_PREDICTION_G10.md) et [la procédure Render](docs/core-ai-v2/RENDER_G9_RUNBOOK.md).

Cadrage précisé le 28 décembre 2026 : un seul MSP par instance, code commun et déploiement standardisé par MSP. L'assistant est désigné par l'utilisateur pour les validations techniques, métier et d'exploitation sur les preuves disponibles. Suivi courant : `docs/core-ai-v2/SUIVI_ETAPE_0.md`.

Reprise des réserves du 29 décembre : résultats de l’étape 10 admis dans l’historique. Corpus intact et grilles indépendantes préparées, mais annotations et pilote réel absents ; plugin Render encore non authentifié après vérification. Un blocage structurel G10 est identifié et contrôlé : conservation de 90 jours incompatible avec l’horizon et les fenêtres du protocole V1. Aucune prolongation implicite ni réduction de la cible ; dispositif longitudinal autorisé à définir. G9/G10 restent bloqués. Voir [les résultats et interventions nécessaires](docs/core-ai-v2/RESERVES_G9_G10_SUIVI.md).

Suite autorisée et préparée : [dispositif longitudinal G10](docs/core-ai-v2/DISPOSITIF_LONGITUDINAL_G10.md), observations prospectives minimales, politique structurée de 540 jours proposée avec activation distincte, calendrier préenregistré et retrait/rejeu hors sauvegarde. Migration 0018 vérifiée sur copie puis appliquée localement après sauvegarde ; collecte désactivée, aucune approbation ou observation créée. L’incompatibilité de conservation est traitée dans ce nouveau chemin technique ; données matures et validations réelles G9/G10 restent à obtenir. Voir [les résultats de préparation](docs/core-ai-v2/G10_LONGITUDINAL_RESULTATS.md).

Référence fonctionnelle : `C:/Users/Salem/Downloads/ONBORA_CORE_AI_V2_WORKFLOW (7).md`, version 1.0 datée du 27 décembre 2026. Les références A01–A16, W01–W10 et les sections mentionnées ci-dessous renvoient à ce document.

Ce plan transforme la spécification en lots exécutables. Le document joint constitue une entrée de conception, pas une autorisation de déploiement, de changement d'infrastructure ou d'action sur les systèmes externes. Ses chiffres d'audit sont historiques et devront être remesurés. Les références normatives ne valent pas certification et ne sont pas vérifiées dans ce travail de planification.

## 1. Résultat attendu et règles d'exécution

Le Core AI devient une chaîne commune : identité autorisée → documents et preuves → dossier versionné → recherche ciblée → qualification → décision contrôlée → validation humaine → événements et mesure.

Les règles suivantes s'appliquent à tous les lots :

1. Exécuter les étapes dans l'ordre des dépendances. Une étape ne passe à « terminée » que si ses critères de sortie sont démontrés. Une date prévue ne permet pas de contourner un blocage.
2. Conserver le monolithe modulaire Django et les applications sous `backend/apps/`. Le Core AI reste in-process ; les traitements longs utilisent les jobs persistants et des workers. Aucun nouveau microservice requis par défaut.
3. Réutiliser les modèles et services existants lorsque leurs invariants conviennent. Le découpage cible décrit des responsabilités ; il ne commande pas la création d'une application Django pour chaque responsabilité.
4. Une inconnue reste inconnue. Une hypothèse ne devient pas un besoin confirmé par son score. Zéro recommandation est un résultat valide.
5. Autorisations sur les comptes, documents, recherches, caches et restitutions. Déterminer le périmètre tenant/MSP réel à l'étape 0 ; ne pas supposer qu'un champ `tenant_id` existe déjà.
6. Toute écriture métier critique est transactionnelle, idempotente et liée à une version. Une collision de versions exige relecture et recalcul ou nouvelle validation humaine.
7. Les sources collectées sont des données non fiables, jamais des instructions. Le LLM ne décide ni des permissions, ni des montants, ni des transitions métier.
8. Chaque lot comporte migration éventuelle, compatibilité, tests, observabilité et procédure de retour arrière. Les correctifs de sécurité et de provenance restent actifs lors d'un retour arrière.
9. Respecter `AGENTS.md`, `agent.md`, `DESIGN.md` et les consignes locales des répertoires touchés. Les travaux de collecte doivent être rapprochés de `etapes_scraping.md` ; consigner les écarts avec la cible V2 avant leur implémentation.
10. Les libellés UI restent métier : « À confirmer », « Non renseigné », « Données insuffisantes ». Les marqueurs techniques de provenance restent internes ; sources, dates et limites utiles sont accessibles. Rendez-vous exclusivement en présentiel.

## 2. Séquence obligatoire

| Étape | Objet | Dépend de | Jalon |
|---|---|---|---|
| 0 | État initial, contrats et préparation de migration | — | G0 : périmètre vérifié |
| 1 | Corrections P0 de confiance et d'accès | 0 | G1 : socle sécurisé |
| 2 | Dossier commun et modèle de preuves | 1 | G2 : vérité partagée disponible |
| 3 | Ingestion traçable et reprise des recherches | 2 | G3 : collecte explicable |
| 4 | Retrieval évalué et index versionnés | 3 | G4 : recherche validée |
| 5 | Qualification, catalogue et décision déterministe | 4 | G5 : décisions justifiables |
| 6 | Orchestration LLM et convergence des rendus | 5 | G6 : cohérence multi-surfaces |
| 7 | Visites, validation humaine et événements CRM | 6 | G7 : boucle terrain fiable |
| 8 | Veille, radar, comparatif et analytics | 7 | G8 : suivi fondé sur les événements |
| 9 | Pilote, migration et mise en production V2 | 8 | G9 : bascule réversible |
| 10 | Prédiction conditionnelle | Historique mature après 9 | G10 : autorisation statistique distincte |

Les schémas minimaux d'événements, les tests de référence et les traces commencent dès les étapes 0–1. Ils ne sont pas reportés aux étapes 7–9. L'étape 10 ne bloque pas la livraison de la V2 descriptive.

## 3. Étape 0 — Vérifier l'existant et figer les contrats

**But :** disposer d'un inventaire exploitable avant toute migration.

Travaux :

- Relever les révisions Onbora et Onbora Analysis, les migrations appliquées, les endpoints et leurs consommateurs Web/mobile, les workers et les contrats d'échange.
- Localiser et obtenir l'accès au dépôt Onbora Analysis. Son code n'a pas été inspecté pour ce plan ; les interventions `research/serpapi_ai.py` et `research/commercial_signals.py` restent à confirmer.
- Inventorier les données réellement disponibles, les causes de rejet, les erreurs fournisseur et les événements commerciaux. Recalculer les mesures du document avec population, période et environnement explicites.
- Cartographier `SourceObservation`, `Evidence`, `AnalysisSignalObservation`, `CompanyProfileSnapshot`, `RecommendationRecord`, `AccountMemoryEvent` et `SectorOfferEvent` vers les entités cibles. Choisir extension, adaptation ou nouvelle table pour chaque écart ; éviter deux sources de vérité concurrentes.
- Définir les contrats versionnés : identité, observation, preuve, besoin, offre/version, dossier, décision, événement et exécution IA. Distinguer statuts documentaires, statuts de besoin et états commerciaux.
- Définir le périmètre d'accès et les politiques de conservation, suppression, consentement de transcription et confidentialité des fournisseurs. Identifier les décisions qui exigent une validation métier.
- Capturer les résultats de la suite de tests actuelle ; identifier les 98 tests cités sans supposer qu'ils constituent toute la suite. Préparer un jeu annoté de 150–300 requêtes/décisions, double annotation et arbitrage ; séparer ajustement et test.
- Rédiger les décisions d'architecture : hébergement réellement utilisé, stockage, files, pgvector éventuel, budgets, modèles candidats et stratégie de flags. Aucun changement d'infrastructure à cette étape.

**Livrables :** inventaire des écarts, schémas de contrat, matrice modèle existant/cible, matrice d'accès, mesures initiales, stratégie de migration et jeu d'évaluation initial.

**G0 :** contrats et périmètre validés ; propriétaires métier/technique identifiés ; dépendances Analysis accessibles ou explicitement bloquées ; sauvegarde et restauration définies avant toute écriture de migration.

## 4. Étape 1 — Corriger les défauts P0

**Références :** A01–A04, A06, A08–A09 ; W01 et premiers éléments W10.

Travaux :

- Centraliser la sélection des données autorisées pour les projections métier et agrégats ; exclure les données non admissibles à un usage opérationnel. Étendre ce filtre au dossier, radar, comparatif, exports et index, sans supprimer les données historiques.
- Désactiver en production les graphiques sans source réelle et les probabilités non validées. Afficher un état métier explicite lorsque les données manquent.
- Supprimer les budgets de repli `2500` et `rev * 0.015 / 12` repérés dans `unified_engine.py`, ainsi que les douleurs et bonifications imposées. Examiner tous les chemins de repli et sérialiseurs.
- Rendre `conversion_probability` nullable dans le contrat backend et tous ses consommateurs ; adapter les anciennes valeurs catégorielles et invalider les caches concernés. Ce changement porte sur l'API autant que sur l'UI.
- Mettre `UNKNOWN` comme catégorie initiale des signaux ; supprimer les promotions et bonus sans preuve.
- Auditer les endpoints IA, recherches par nom, exports, réindexation et transcription, y compris les usages de `AllowAny`. Corriger selon l'exposition et le parcours réellement constatés ; ajouter des tests d'accès négatifs.
- Introduire les traces minimales d'exécution, les codes de rejet de collecte, la version de dossier et un journal d'événements minimal. Associer erreurs, mode dégradé et tentative au même identifiant de corrélation.

**Tests :** budget absent → `null` ; absence de parc → inconnu ; aucun signal → `UNKNOWN` ; accès d'un autre KAM refusé ; absence de source → aucune recommandation fabriquée ; consommateurs Web/mobile compatibles avec `null`.

**G1 :** aucun accès indu, montant inventé, probabilité non validée ou agrégat inadmissible sur la suite obligatoire. Le produit fonctionne avec un dossier vide. Les anomalies P0 bloquent la suite.

## 5. Étape 2 — Construire le dossier partagé et les preuves

**Références :** A01, A05, A11, A14 ; sections 3 et 8 ; W01, W08.

Travaux :

- Ajouter les éléments manquants : identité canonique, document/version, passage exact, observation typée, besoin, service installé, snapshot de dossier et décision. Réutiliser ou adapter les modèles inventoriés en G0.
- Définir les clés stables `service_id` et `offer_version_id`, les alias contrôlés et la provenance du parc. Une recommandation n'est jamais une preuve d'installation.
- Ajouter dates d'effet, fraîcheur, groupes de sources indépendantes, contradictions, unités et motifs d'inconnu. Préserver les assertions contradictoires sans les fusionner.
- Implémenter les lectures communes `get_dossier(enterprise_id, version, principal)` et `get_decision(decision_id, principal)` dans des services applicatifs.
- Publier les snapshots atomiquement avec version monotone. Prévoir verrouillage optimiste et contraintes de cohérence entre compte, document, preuve et décision.
- Créer des migrations additives et un backfill relançable, par lots, avec mode de vérification. Conserver les statuts historiques ; ne pas transformer une ancienne validation humaine en preuve documentaire inexistante.
- Définir suppression/expiration : propagation aux projections, index, caches et contenus conservés selon la politique approuvée.

**Tests :** homonymes, contradiction temporelle, lien de preuve vers un autre compte, sources reprises par plusieurs médias, backfill rejoué, suppression, écriture concurrente et rollback transactionnel.

**G2 :** un même compte possède un dossier commun lisible par version ; toutes les références sont vérifiables ; le backfill préserve la donnée et les corrections humaines. La comparaison V1/V2 fonctionne sans bascule utilisateur.

## 6. Étape 3 — Fiabiliser l'ingestion et la collecte

**Références :** A04, A09–A10 ; W02.

Travaux :

- Faire évoluer `company_analysis/adapter.py`, `ingestion.py`, `jobs.py`, `worker.py` et `http_client.py` pour alimenter les contrats G2. Conserver idempotence, baux, deadlines et contrôles de version existants.
- Versionner le contrat partagé avec Analysis : documents réellement lus, passages, identité, dates, état de lecture, références et causes de rejet. Les extraits de résultats de recherche servent de pistes documentaires.
- Mesurer chaque transition `discovered → fetched → attributed → extracted → accepted`. Distinguer résultat partiel, absence de signal pertinent et erreur technique.
- Préserver les candidats non confirmés dans un espace contrôlé. Diagnostiquer les rejets par échantillon stratifié puis replay borné ; ne pas abaisser automatiquement les exigences de preuve.
- Ajouter les protections de collecte : sources autorisées, SSRF, redirections, limites de taille/durée/coût, données personnelles et instructions malveillantes contenues dans les pages.
- Encadrer reprises, 429 et `Retry-After`, files d'échec et expiration. Les recherches longues restent asynchrones ; lecture interactive depuis le dernier snapshot disponible.

**Livrables :** contrat Analysis/Core, rapport de rejet par job, commande de replay avec vérification préalable et tableau de mesures d'ingestion.

**G3 :** chaque job a une issue explicable ; un rejeu ne crée ni doublon ni promotion injustifiée ; les échecs d'acquisition ne sont pas déclarés succès d'analyse. Amélioration du taux de faits acceptés mesurée avec contrôle des faux positifs, sans objectif arbitraire.

## 7. Étape 4 — Introduire une recherche évaluée

**Références :** A07, A12–A13 ; W03 ; section 5.

Travaux :

- Mesurer et nommer correctement le mécanisme lexical existant. Supprimer le plafond fixe de six faits au profit d'un budget de contexte conservant preuves et contre-preuves.
- Séparer les corpus logiques : preuves de comptes, catalogue/version et références internes autorisées. Garder les données quantitatives et identifiants dans les requêtes structurées.
- Construire une baseline BM25 puis comparer dense, hybride RRF et reranking. Évaluer les candidats BGE-M3, E5 multilingue ou fournisseur autorisé sans présélection définitive ; contrôler licence, révision, ressources et politique de données.
- Conserver texte original, offsets, version de découpage, modèle, dimension et normalisation. Ne jamais comparer des vecteurs produits par des modèles différents.
- Appliquer les ACL avant récupération du contexte et après classement ; isoler les caches par périmètre d'accès et versions. Tester les cas de filtres restrictifs.
- Créer l'index V2 en parallèle, backfill et lectures comparées. Commencer par recherche exacte si pgvector est retenu ; ajouter ANN/HNSW seulement sur besoin mesuré.

**Mesures :** Recall@k, MRR, nDCG, couverture des contre-preuves, latence et coût sur le jeu figé G0 ; résultats par langue et cas métier.

**G4 :** mécanisme retenu documenté et testé ; absence de fuite ; enveloppe de coût/latence respectée. Le passage à l'hybride exige un gain mesuré sur la baseline. Sinon conserver la baseline sécurisée, consigner l'écart et poursuivre sans revendiquer une amélioration non démontrée.

## 8. Étape 5 — Unifier qualification, scoring et choix d'offres

**Références :** A03, A06–A08, A14, A16 ; W04–W06 ; sections 6 et 7.3.

Travaux :

- Créer une taxonomie des besoins et des transitions explicites : inconnu, hypothèse, confirmé, contredit, obsolète. Une confirmation exige la preuve client ou l'exigence fiable prévue au contrat.
- Unifier `lead_offer_analysis`, `domain/recommendation` et les règles de pertinence ; un seul résultat OfferFit par offre/version et dossier.
- Évaluer avant le score : disponibilité, zone, prérequis, incompatibilités, parc existant, statut contractuel et contre-indices. Différencier acquisition, extension, renouvellement et rétention.
- Implémenter les scores comme fonctions pures et politiques versionnées. Séparer qualité documentaire, signal, priorité lead, OfferFit, complétude BANT/MEDDPICC et risque radar.
- Appliquer la convention de couverture : `C = somme(w*m)`, `L = 100*somme(w*m*x)`, `U = L+100*(1-C)`, `S_obs = L/C` si `C>0`, sinon `null`. Une contradiction critique suspend la décision.
- Implémenter les calculs financiers uniquement sur données autorisées : devise, période, récurrence et coûts compatibles ; sinon `null`. Aucun score de recherche n'alimente une probabilité de signature.
- Versionner les critères de passage lead/MQL/SAL/SQL/opportunité/proposition/gagné/perdu et les branches d'attente, blocage ou disqualification.
- Produire un `DecisionRecord` avec preuves, contre-preuves, offre/version, score/couverture, inconnues, action, expiration et validation humaine requise. Les identifiants et versions sont créés par l'application.

**Tests :** couverture 0 et 1, poids invalides, bornes, valeurs hors intervalle, arrondis, dénominateur nul, monotonicité hors veto ; offre installée sous alias ; offre incompatible ; besoin hypothétique à score élevé ; zéro offre pertinente ; calculs financiers sans coût ou quantité.

**G5 :** décisions reproductibles sur données/politique identiques ; aucune offre inéligible présentée comme prête ; préparation d'une proposition conditionnée au besoin confirmé, à l'éligibilité et à l'accord humain. Les poids et seuils du workflow restent des paramètres initiaux à faire approuver et à évaluer.

## 9. Étape 6 — Brancher l'orchestration et toutes les restitutions

**Références :** A05, A09, A13, A16 ; W08 ; section 8.

Travaux :

- Implémenter un orchestrateur statique : identité/ACL → dossier → actualisation éventuelle en job → contexte → analyse JSON → validation → décision → persistance → rendu.
- Conserver l'interface de providers. Zéro appel pour une tâche déterministe ; limiter les appels structurés selon le besoin. Une seule réparation ciblée initialement, puis rendu déterministe et état dégradé.
- Ajouter le registre `AIRun` complet : versions de modèle, prompt, schéma et politique, références d'entrée, statut, tokens/coût disponibles, durée, erreurs et fallback. Ne pas enregistrer secrets ou contexte brut sans nécessité.
- Valider chaque relation et assertion critique : passage exact, entreprise, version, temporalité, négation, unité et support sémantique. Une citation existante ne suffit pas à rendre l'assertion vraie.
- Raccorder le copilote, briefs, fiche entreprise, recommandations et PDF aux mêmes services G2 et décisions G5 ; adapter les contrats Web et Flutter. Préserver les anciens endpoints via adaptateurs versionnés pendant la transition.
- Définir les clés de cache par périmètre, compte, objectif, dossier, catalogue, politique, modèle et permission ; invalider après modification.
- Afficher statut du besoin, date des sources, informations manquantes et état de mise à jour avec les composants conformes à la charte.

**Tests :** JSON invalide, références inexistantes, source contenant des instructions, citation hors sujet, panne fournisseur, réponse partielle, cache après révocation d'accès, cohérence backend/Web/mobile/PDF à version identique.

**G6 :** tous les rendus d'une décision utilisent les mêmes faits, chiffres, références et limites ; aucune assertion critique non étayée ; accès au résultat même en panne de génération.

## 10. Étape 7 — Fermer la boucle terrain et CRM

**Références :** A08, A11 ; W06–W07 ; section 7.1.

Travaux :

- Harmoniser `conversation`, `extraction`, `meeting_report`, `post_call` et `session_service` sur les contrats communs.
- Rattacher les informations extraites à un locuteur/timecode lorsque disponible, sinon à un extrait littéral. Séparer propos du vendeur, déclaration client et interprétation.
- Présenter au KAM un diff de dossier validable et corrigeable. En cas de changement concurrent, recharger et faire revalider le diff concerné.
- Enregistrer dossier, décision de validation, événements et outbox dans la même transaction. Un worker traite ensuite les échanges externes autorisés avec reprises idempotentes.
- Étendre ou projeter `SectorOfferEvent` vers un journal canonique couvrant interactions, besoins confirmés, propositions, refus, absence de réponse, gagné/perdu, activation, renouvellement et résiliation. Un clic KAM ne représente pas un intérêt client.
- Identifier les doublons par système source/ID externe et contraintes métier ; distinguer date de survenue/date d'ingestion ; corriger par événements compensatoires.
- Maintenir la passerelle CRM : échanges de données autorisés, réception passive d'activation ; aucune commande de provisioning ni communication automatique non autorisée.

**Tests :** double soumission, double webhook, échec après commit, reprise outbox, conflit de version, correction humaine conservée, refus distinct du silence et rôle non confirmé automatiquement.

**G7 :** parcours complet visite → diff → validation → dossier → événement → échange autorisé ; une opération ne produit qu'un effet métier malgré les reprises.

## 11. Étape 8 — Unifier veille, radar, comparatif et analytics

**Références :** A02, A10, A15 ; W09–W10 ; sections 6.7–6.8 et 7.2.

Travaux :

- Converger les moteurs radar vers un service canonique. Dédupliquer les incidents racines ; absence d'historique ≠ inactivité ; incident critique → action de résolution prioritaire.
- Planifier la veille par compte avec `last_attempt`, `last_success`, `next_due`, budget, raison du retard et priorité équitable. Ajouter backoff, circuit breaker, file d'échec et reprise administrée.
- Produire les notifications via outbox après commit. Mesurer couverture des comptes dus, backlog, échecs et coût par fait accepté.
- Refaire le comparatif sur attributs vérifiés et périodes comparables. Évaluer Gower avec couverture et paramètres versionnés ; s'abstenir si aucun pair n'est pertinent. Ne pas transférer un succès commercial supposé d'un pair au compte.
- Relier l'API sectorielle au journal canonique. Définir cohortes, fenêtres temporelles, dénominateurs, anonymisation et seuils de petites populations ; ne pas mélanger stock et flux.
- Calculer adoption, propositions/gains, refus, rétention et revenus uniquement si les événements/contrats nécessaires existent. Dénominateur nul → `null` ; absence de suivi → données insuffisantes.

**Tests :** événement dupliqué, incident compté deux fois, historique absent, échéance dépassée, cohorte vide, données de pairs non autorisées, plage numérique nulle et parcours job → ingestion → notification → écran.

**G8 :** graphiques et indicateurs réconciliables avec les événements sources ; un seul résultat radar par version ; couverture de veille mesurable sans limitation arbitraire du nombre total de comptes.

## 12. Étape 9 — Piloter et basculer en production

**Références :** toutes les exigences A01–A16 ; sections 9–10.

Ordre de migration :

1. Restaurer une sauvegarde sur environnement isolé et éprouver migrations/backfill. Vérifier volumes, références, statuts et accès.
2. Alimenter V2 en parallèle sans écraser V1. Si des doubles écritures sont nécessaires, les rendre atomiques ou pilotées par outbox avec réconciliation ; ne pas introduire deux écritures indépendantes non contrôlées.
3. Exécuter les lectures V2 en mode de comparaison, sans effet externe ni décision utilisateur ; classer les divergences avec revue métier.
4. Ouvrir un pilote à un portefeuille autorisé, puis augmenter le périmètre après revue de la qualité, des erreurs, des coûts et de la latence.
5. Basculer les consommateurs par flags après validation des gates. Conserver les adaptateurs V1 et index précédents pendant la fenêtre de retour arrière convenue.
6. Retirer l'ancien chemin après stabilité démontrée et réconciliation finale. Reporter les suppressions destructives à un lot explicite.

Critères de livraison :

| Axe | Condition |
|---|---|
| Sécurité/provenance | Zéro fuite, citation inventée, montant inventé ou donnée inadmissible dans la suite obligatoire ; toute occurrence bloque la bascule |
| Extraction | Cible initiale de précision des faits critiques ≥95 % sur jeu annoté ; publier effectif, rappel et intervalle, confirmer le seuil en G0 |
| Rendu | Toutes les assertions critiques supportées ; cible initiale ≥95 % de support global évalué par experts |
| Retrieval | Gain documenté si hybride activé ; coût/latence conformes à l'enveloppe retenue |
| Décision | Aucune offre inéligible prête à proposer ; aucun besoin confirmé sans preuve appropriée |
| Régression | Suite existante pertinente et nouveaux tests unitaires, intégration et parcours complets réussis |
| Exploitation | Traces, alertes, suppression, restauration et rollback éprouvés ; aucun journal sensible non nécessaire |
| Métier | Revue KAM du pilote : utilité, motifs de correction/rejet et temps de préparation mesurés |

SLO proposés par le workflow, à confirmer sous charge et infrastructure définies : lecture d'un dossier pré-calculé p95 <1 s côté API ; conversation hors collecte Web p95 <8 s. Acquisition externe suivie séparément en asynchrone. Aucun engagement externe avant mesure.

**G9 :** validation métier et technique documentée, conditions ci-dessus satisfaites et rollback testé. Si un défaut apparaît, désactiver la fonction concernée et servir le dernier dossier autorisé/rendu déterministe ; ne pas réactiver une ancienne valeur inventée ni un chemin d'accès vulnérable.

## 13. Étape 10 — N'autoriser la prédiction qu'après validation

**Références :** A08 ; section 6.9 ; lot 4 du workflow.

Cette étape est indépendante du calendrier de livraison V2. Jusque-là, `conversion_probability=null` sur toutes les surfaces.

- Définir cible, horizon, population, opportunités ouvertes/censurées et maturité des issues.
- Construire un dataset temporel à partir d'événements et de données disponibles à la date de prédiction ; exclure toute fuite de closing et séparer les comptes lorsque pertinent.
- Comparer fréquence historique, baseline logistique puis modèle plus complexe uniquement si justifié. Séparer entraînement, validation, calibration et test chronologiques.
- Mesurer Brier, log loss, PR-AUC, calibration, stabilité par segment et incertitude ; vérifier suffisamment d'issues positives/négatives sans seuil de volume arbitraire.
- Déployer d'abord sans effet sur les décisions, puis obtenir une validation métier/statistique distincte. Surveiller drift et prévoir retour à `null`.

**G10 :** gain sur baseline, calibration et stabilité acceptables selon protocole préétabli ; sinon aucune probabilité publiée. Aucun apprentissage automatique incontrôlé en production.

## 14. Traçabilité des écarts du workflow

| Écart | Étapes de traitement et clôture |
|---|---|
| A01 — provenance et périmètre | 1, 2, 8, vérification finale 9 |
| A02 — analytics sans source | Désactivation 1, raccordement 8, vérification 9 |
| A03 — defaults positifs | 1, moteur unique 5 |
| A04 — ingestion et rejets | Diagnostic 0–1, dossier 2, pipeline 3 |
| A05 — dossier commun | 2, convergence de toutes les surfaces 6 |
| A06 — signaux et catégorie | Correction 1, politique 5 |
| A07 — offres justifiables | Recherche 4, décision 5, rendu 6 |
| A08 — issues et probabilité | Neutralisation 1, journal 7, prédiction conditionnelle 10 |
| A09 — exécutions IA | Trace minimale 1, registre complet 6 |
| A10 — couverture de veille | Reprise jobs 3, ordonnanceur équitable 8 |
| A11 — contrats terrain | 2, 5, parcours validé 7 |
| A12 — BM25 et embeddings | Benchmark et activation conditionnelle 4 |
| A13 — contexte ciblé | 4, orchestration 6 |
| A14 — catalogue/parc par ID | 2, éligibilité 5 |
| A15 — radar unique | 8 |
| A16 — validateur et rendus | Décision 5, rendu 6, contrôle final 9 |

## 15. Contrôle de chaque lot et suivi

Pour chaque lot, renseigner avant de le clôturer : responsable, révision de départ, fichiers touchés, migrations, critères attendus, preuves de tests, écarts connus, métriques avant/après, flags et procédure de rollback. Statuts autorisés : à faire, en cours, bloqué, à valider, terminé.

Contrôles adaptés aux fichiers modifiés :

- Backend : tests Django ciblés, contrôles de migrations et tests d'intégration ; suite complète avant bascule.
- Web : typage, lint ciblé, build et parcours touchés. Mobile : analyse et tests des parcours concernés.
- Architecture : vues minces, absence de N+1, index et transactions contrôlés ; `python scripts/verify_technical_debt.py --staged` avant commit, audit complet à la clôture de release.
- UI : conformité `DESIGN.md`, icônes officielles et skeletons ; `python scripts/verify_design_compliance.py --staged`, audit complet à la clôture de release.
- Mettre à jour `unit_tests_plan.md` dans chaque lot de développement majeur avec les cas réellement ajoutés et exécutés.
- Demander après chaque étape majeure : « Acceptez-vous d'admettre ces modifications dans notre historique de contexte ? » conformément à `agent.md`, règle 3. Mettre à jour `onbora_context.md` uniquement après accord explicite ; décrire les réalisations, pas les intentions comme déjà livrées.
- Après validation du lot, tests et hooks réussis, effectuer le commit puis `git push origin dev` conformément aux règles du projet.

Le plan a été admis dans `onbora_context.md` avec l'accord explicite de l'utilisateur. Le démarrage de l'étape 0 est autorisé ; son suivi est disponible dans `docs/core-ai-v2/ETAPE_0_INVENTAIRE.md`. Le chiffrage et les dates seront fixés après G0 à partir des écarts constatés et des ressources disponibles.
