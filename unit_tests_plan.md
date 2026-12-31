# Plan de Tests Unitaires — Onbora

### Suivi unique et cartes Core AI — 31 décembre 2026

- 1 719 tests backend réussis avec `ONBORA_RESEARCH_ACQUISITION_ENABLED=false` : niveaux de suivi, échéance dépassée, preuve validée qui relève sans baisser, accord entre portefeuille et radar, filtre inconnu refusé, questions ouvertes sans fausse confirmation. Lecture du portefeuille constante à 15 requêtes.
- 41 tests Flutter réussis, dont deux nouveaux (dossier, reprise après erreur). Le test du portefeuille Intelligence commerciale est retiré avec cet écran. Build et typage Web réussis, écrans KAM, KAM Office et back-office vérifiés dans un navigateur sans erreur réseau.

- Informations clés d’un compte : les huit points sont listés un par un (connu avec sa valeur, à confirmer avec l’indice de la fiche, à trouver avec sa question) ; un indice n’est jamais compté comme connu. 441 tests Core AI et 41 tests Flutter réussis.

- Signaux et recommandations : chaque information publique utile donne une hypothèse, une question et des offres du catalogue RDC à explorer ; un financement ne devient jamais une offre ; les mentions administratives sont écartées ; une offre installée n’est pas reproposée. 475 tests Core AI et veille, 41 tests Flutter.

### Convergence des interfaces Core AI

- 1 717 tests backend réussis en 52,088 s : six nouveaux tests du workspace, accès inter-KAM, pagination, authentification, qualification commune, absence de tarif/probabilité inventés dans le copilote. Deux anciens tests Sales autorisant un compte non affecté deviennent des tests de refus avant création de session.
- Build Web et TypeScript réussis ; analyse Flutter des quatre fichiers modifiés sans anomalie. Audits complets design 382 fichiers et architecture 532 fichiers réussis. Aucun schéma modifié.
- API locale authentifiée : portefeuille et compte HTTP 200, périmètre 1 341 comptes ; faits et besoins non documentés restent inconnus. Aucune activation G9/G10 et aucun déploiement distant.

### Dispositif longitudinal G10 et suite G9 — 29 décembre 2026

- **1 711 tests backend réussis en 49,788 s**, soit 32 nouveaux tests longitudinaux depuis `684f839`. Premier lot ciblé : 115 tests G7/G10 réussis en 11,699 s, avant ajout du refus d’export individuel. Bases isolées, réseau externe fermé ; aucun entraînement métier, label client ou faux avis KAM créé.
- Tests avec horloge contrôlée et vrais services de préparation/validation G7 : capture numérique à la date réelle de validation, valeurs/échéance immuables, preuve conservée au plus 90 jours, politique structurée distincte, arrêt par flag/approbation manquante/périmée/acteur inactif, dates inconnues et captures tardives refusées, validation métier et capture dans la même transaction.
- Issue explicitement liée, closing séparé des variables initiales, silence jamais négatif, compensation, incompatibilité du calendrier, audit futur refusé, intégrité des métadonnées, ACL et scope. Évaluation après expiration et effacement normaux des textes, sous la durée propre de l’attestation ; aucune extrapolation de qualité réelle depuis ces tests.
- Retrait explicite : exclusion immédiate, effacement en cascade des observations/issues, renforcement d’un ancien motif d’expiration, reprise du registre après réinsertion de lignes restaurées, anciennes entrées traitées comme retraits. Expiration forcée d’une source encore valide refusée ; échéance propre des observations et purge vérifiées. Exports individuels longitudinaux désactivés.
- Quatre contrats exécutables G10 exportés/vérifiés, contrats G2/Research et douze contrôles structurels vérifiés. Modèles sans dérive après 0018. Audits complets réussis : 528 fichiers Python backend et 375 fichiers UI. Aucun nouveau build Web ni test Flutter pour ce lot sans changement d’interface.
- Copie : 0018 appliquée/inversée/réappliquée, trois tables vides, 1 341 comptes, données métier et clés étrangères conservées, sources/registre inchangés. Application locale après sauvegarde privée : aucune migration en attente, aucun consentement ou observation, collecte désactivée. Un contrôle initial mélangeant lecteurs SQLite/Django a été remplacé par une comparaison avec le même lecteur SQLite ; toutes les empreintes métier sont conservées. Registre identique à la copie avant migration.
- G9 : plugin réinterrogé et toujours `USER_NOT_LOGGED_IN` ; corpus de 180 cas intact et aucune annotation A/B ou arbitrage. Aucun déploiement ni pilote réel. G10 : chemin technique longitudinal préparé, politique de 540 jours à approuver, aucune collecte activée, aucune probabilité publiée. Voir `G10_LONGITUDINAL_RESULTATS.md`, `DISPOSITIF_LONGITUDINAL_G10.md`, `longitudinal-g10-copy.json`, `local-longitudinal-g10-verification.json`.

### Reprise des réserves G9/G10 — 29 décembre 2026

- **56 tests ciblés réussis en 3,474 s** : 48 tests de prévision et 8 de préparation des revues. Quinze nouveaux tests par rapport au lot `a1d8c62`. Le protocole à 90 jours est refusé avant apprentissage ; réduire seulement l’horizon ne rend pas admissible une fenêtre d’entraînement trop ancienne. Une durée de source incohérente dépassant 90 jours et une référence de dérive altérée sont rejetées. Les anciens tests de journal utilisent maintenant des captures/expirations compatibles et un horizon court explicitement réservé aux tests ; aucune validation de la cible métier à 90 jours n’en est déduite.
- Revue : empreinte et effectifs du corpus, doublons de cas/faits, fuite de groupe entre développement et test, sortie privée nouvelle, texte non recopié, champs laissés à `null`, corpus déjà annoté refusé comme référence aveugle. Aucune indépendance ou précision n’est déclarée à partir de fichiers préparés.
- **Suite complète : 1 679 tests backend réussis en 49,397 s**, bases isolées et réseau externe fermé. Aucune migration ni dérive des modèles ; contrats G2/Research et douze contrôles structurels validés. Audits complets : **522 fichiers Python** et **375 fichiers UI**, sans anomalie détectée. Aucun nouveau build Web ou test Flutter pour ce lot sans changement d’interface.
- Nouvel audit de copie en lecture seule : 1 341 comptes, 0 événement, 0 revue, aucune migration en attente localement, génération 0, aucun avis KAM ni échantillon de surface. Empreintes source/copie/registre conservées. Incompatibilité du protocole explicitée : source d’entraînement admissible la plus récente âgée d’au moins 1 001 jours, contre 90 jours de conservation.
- Corpus privé : 180 cas intacts, 138 développement/42 test, 95 faits proposés, aucune annotation A/B ou arbitrage. Deux grilles de 180 lignes préparées sans réponse préremplie, sans citation ; aucune livraison à des tiers.
- Render : plugin interrogé deux fois, toujours `USER_NOT_LOGGED_IN` ; aucun service inspecté ou ressource créée. Les preuves locales ne sont pas promues en validations G9/G10. Voir `RESERVES_G9_G10_SUIVI.md`, `review-readiness-g9.json`, `forecasting-g10-readiness-copy.json`, `render-access-g9-followup.json`.

### Core AI V2 — étape 10, prédiction conditionnelle (29 décembre 2026)

- `apps.ai_core.test_forecasting_g10` : **41 nouveaux tests réussis** en 1,984 s. Protocole strict, dates conscientes du fuseau, coupure future et fenêtres incohérentes rejetées, vecteur fixe et indicateurs d’inconnues ; Brier/log loss/AP vérifiés sur valeurs connues, ex aequo, classes absentes, non-finis et incertitude de Wilson.
- Bootstrap apparié par compte reproductible ; gain non prouvé avec un seul groupe. Fréquence lissée, logistique et calibration monotone ; quatre partitions, purge des comptes/propositions répétées, première proposition censurée non remplacée par un succès, horizons traversant les bornes et labels connus tardivement exclus. Essai complet isolé gardant la publication fermée.
- Parcours G7 avec véritables appels de préparation/validation : proposition ouverte censurée, perte explicitement reliée, gain signé sans fuite du closing, issue tardive/antérieure, absence de liaison, preuve non vérifiée, compensation, retrait du parent même sans observations, décision corrompue et validation après coupure. Requêtes groupées en nombre constant sur plusieurs événements.
- CLI réservée aux administrateurs actifs, audit sans apprentissage, export privé sans citation, absence de candidat faute de données, contrôle du chemin privé et invalidation après retrait des sources. Dérive incluant les inconnues et empreintes liées au protocole/instance/population ; aucun chargement du modèle dans les réponses métier.
- **Suite complète : 1 664 tests backend réussis en 46,971 s**, réseau externe bloqué et bases dédiées. Contrats G2/Research/G5/G6/G7/G9 et douze contrôles structurels vérifiés ; aucune migration ou dérive de modèles. Audits complets : 518 fichiers Python backend, 375 fichiers UI, aucune anomalie détectée. Aucun changement ni nouvelle exécution Web/Flutter dans ce lot backend.
- Copie locale en lecture seule : **1 341 comptes**, **0 événement canonique et 0 revue terrain**, partitions vides, **aucun entraînement métier**. Cinq requêtes sur cette copie vide de journal, rejeu identique, copie et sources conservées par empreinte, registre des retraits inchangé, aucun réseau. Voir `forecasting-g10-copy.json` et `ETAPE_10_RESULTATS.md`.
- **G10 non franchi**, métriques réelles inconnues, aucune probabilité publiée. Seuils du protocole et exploitation prédictive soumis à validation métier/statistique distincte. Aucun pilote de production, déploiement ou apprentissage automatique ; G9 conserve ses réserves indépendantes.

### Core AI V2 — étape 9, préparation du pilote et retour arrière (29 décembre 2026)

- `apps.ai_core.test_rollout_g9` : **31 tests**, contrôle par instance/version/cohorte, défaut fermé hors local, générations concurrentes refusées, preuve expirée/incomplète ou autre version/environnement rejetée, dénominateurs inconnus/non-finis et précision calculée avec rappel/intervalles ; zéro fuite ou assertion interdite tolérée. Passage général conditionné à 24 h de pilote et une revue KAM distincte de l’opérateur.
- Contrôles DRF : périmètre pilote intersecté avec les ACL existantes, aucun pair/compte hors cohorte, contexte réinitialisé après erreur, cache privé interdit, acquisition/échange non autorisés par un simple pilote de lecture. Reprise de jobs en pause, absence de nouveau claim après arrêt, file d’échec en cas de propriétaire révoqué et aucune donnée métier supprimée par le retour à `off`.
- Comparaison en mode `shadow`, rejouée sans doublon, aucune collecte ni décision commerciale. Retours KAM structurés, motifs obligatoires pour corrections/rejets ; métriques contenant seulement version, génération, classe de surface, latence et code HTTP.
- `test_runtime_startup` : **4 tests**, HTTP seul après contrôle du runtime, worker explicite sous opérateur, bootstrap sans application/worker/base et endpoint de maintenance ne servant aucun fichier.
- Suite backend : **1 623 tests réussis**, dont 35 nouveaux tests G9 ; réseau externe bloqué, bases dédiées. Flutter : **25 tests réussis**. Typage/build Web et lint ciblé réussis pour l’écran et le formulaire d’avis. Audits complets d’architecture et de design, contrats G2/G5/G6/G7/G9 et contrôles structurels sans dérive.
- Sur copie : 1 341 dossiers/index matérialisés deux fois sans doublon, comparaison de tous les comptes et 1 008 divergences V1/V2 nécessitant revue ; données des tables métier historiques conservées par empreinte, source/registre en lecture seule. Trente lectures de dossier et trente restitutions HTTP déterministes chronométrées ; aucune mesure de conversation fournisseur réelle ni de charge de production déduite de ces cas.
- Retour arrière : pilote sans preuve refusé, transition vers `off`, nouvelles lectures et effets arrêtés, snapshots/index et données historiques conservés. Migration 0017 appliquée/inversée/réappliquée sur copies, puis appliquée localement après sauvegarde privée ; aucun pilote ni retour KAM fabriqué dans la base active.
- Render : configurations YAML validées avec le schéma officiel, seed et migrations retirés de la construction automatique, autodeploy désactivé, modèle de production séparé avec stockage persistant et bootstrap fermé. Aucune ressource distante créée ; accès encore non authentifié au dernier essai. **G9 non franchi** : preuves indépendantes, pilote réel et vérification du runtime distant manquent. Voir `ETAPE_9_RESULTATS.md`, `rollout-g9-copy.json`, `recovery-g9.json`, `local-g9-verification.json`, `render-g9-validation.json`.

### Core AI V2 — étape 8, projections et veille canonique (28 décembre 2026)

- `apps.ai_core.test_intelligence_g8` : **36 tests ajoutés**. Unicité du radar par empreinte/version, convergence des trois adaptateurs, incidents racines dédupliqués et résolution prioritaire, incident résolu retiré, absence d’historique inconnue, interactions sans date exclues, contrat dépassé conservé, correction compensatoire, retrait de preuve, accès inter-KAM et réaffectation pendant lecture. Un compte sorti du portefeuille ne fausse pas le dénominateur de veille.
- Gower : attributs étayés, fraîcheur et écart de périodes, couverture, plage numérique nulle exclue, abstention sans pair pertinent et aucune prédiction commerciale transférée. Lectures groupées en nombre constant de requêtes.
- Secteurs : cohorte vide ou faible, minimum de cinq comptes et suppression des petites cellules, dédoublonnage par compte/événement, journal compensé et clics KAM exclus, trace interne réconciliable et absence d’identifiants individuels dans les agrégats HTTP. Stocks vérifiés séparés des flux datés ; coûts concurrents et prix absents des preuves exclus du récurrent contractuel ; réalisé/rétention/adoption non établis restent `null`.
- Veille : tous les comptes éligibles inscrits, rotation équitable, trois jobs simultanés par propriétaire, budget journalier, backoff, circuit ouvert, file d’échec et reprise administrateur sans lever le budget. Propriétaire saturé traité en groupe ; reprise d’un job terminé avant son callback ; transaction annulée sans notification, outbox répétée sans doublon et accès révoqué fermé.
- Parcours strict réel dans la base de tests : deux opérations du worker, ingestion documentaire, deux faits acceptés, outbox après commit, lecture de la notification par l’API utilisée à l’écran et couverture des comptes dus égale à 1 sur ce cas. Aucun appel externe.
- Suite backend : **1 588 tests réussis**, base dédiée et réseau externe bloqué. Contrats et 12 contrôles structurels réussis, modèles sans dérive ; audits d’architecture et de design validés.
- Flutter : **25 tests réussis** ; nouveau test de saisie explicite de l’identifiant racine, locuteur restant inconnu et criticité non inférée. Analyse des deux fichiers modifiés sans anomalie. Web : TypeScript, lint ciblé et build réussis (66 pages statiques générées), écran `/kam/intelligence` avec chargement/erreur/vide/succès, valeurs inconnues explicites et pagination.
- Copie isolée : `intelligence-g8-copy.json`, 1 341 dossiers/projections, 121 comptes éligibles suivis sans plafond total, rejeu sans doublon et aucun job lancé. Tous les radars restent inconnus en l’absence de preuves suffisantes ; la couverture réussie ne devient pas artificiellement positive. Bases et registre source inchangés pendant l’exercice.
- Restauration : `recovery-g8.json`, migration 0016 appliquée/inversée/réappliquée, trois tables nouvelles, volumes historiques conservés et restauration Analysis en 51,27 s avec budget 180 s. Aucun serveur/worker de production démarré. Bilan et limites : `docs/core-ai-v2/ETAPE_8_RESULTATS.md`.
- Application locale ensuite : sauvegarde privée vérifiée, migration 0016 appliquée sans dérive ni migration en attente, volumes historiques conservés. Les cinq surfaces de lecture authentifiées répondent 200 sans créer de ligne G8 ; transport strict maintenu, réception fournisseur fermée, aucun worker lancé. Preuve : `local-g8-verification.json`.

### Core AI V2 — étape 7, boucle terrain et échanges autorisés (28 décembre 2026)

- `apps.ai_core.test_field_review_g7` : **36 tests ajoutés**, parcours source littérale → diff → attribution → validation → G2/G5 → journal → outbox ; mêmes IDs après reprise, source/ID externe réutilisés, annulation transactionnelle après échec tardif, correction par révision, conflit/rebase puis revalidation, extraits/timecodes, citation/valeur inventée, vendeur/non-confirmé, rôle ou score sans preuve, refus distinct du silence, signature/date nécessaires à une issue gagnée, compensation append-only, refus de publication après rejet et date inconnue conservée à null.
- Échanges : autorisation séparée, compte CRM explicite, destination empreintée, révocation/retrait, reprise d’un bail expiré, jeton de fencing, cinq tentatives bornées, réponse incertaine rejouée vers le même ID distant, un seul PATCH de note par tentative, double notification d’activation et collision de contenu. Le retrait parent/dérivé purge les payloads et reçus sans réécrire une livraison historique.
- Suite backend complète hors ligne : **1 552 tests réussis en 48,822 s**, sur base dédiée, fournisseur fake et connexions externes bloquées. Les anciens tests sont alignés sur la nouvelle autorisation CRM asynchrone, la réception fournisseur authentifiée et l’absence de confirmation fondée sur un titre/score ou un clic d’activation. Aucun contrat client n’est créé par ces clics.
- Flutter : **24 tests réussis**, dont trois nouveaux tests de diff (locuteur non confirmé, attribution client sans confirmation automatique, conflit/reprise, diff vide). Analyse ciblée sans anomalie sur l’éditeur, l’action de revue, le compte rendu, le repository et les tests. Les anciens parcours KAM, formats d’écran et contrats de valeurs inconnues sont conservés.
- Web : TypeScript, build et lint ciblé réussis pour `FieldReviewEditor`, `FieldReviewAction`, `KamMeetingReportForm` et `KamVisitReportView`. L’ancien code d’envoi CRM immédiat inactif et l’erreur de cycle d’effet de la vue de rapport sont supprimés. La dette historique du fichier Copilot non modifié dans ce lot reste celle documentée en G6.
- Contrats : exports G7 de modifications/événements vérifiés, G2/G5/G6 sans dérive et 12 contrôles structurels préparatoires réussis. `makemigrations --check --dry-run` ne détecte aucune dérive.
- Copie isolée : `scripts/verify_field_g7_copy.py`, validation répétée sans doublon, un besoin confirmé et un échange autorisé ; deux tentatives après réponse incertaine, un seul identifiant distant, source SQLite inchangée, aucun réseau externe. Rapport `docs/core-ai-v2/field-g7-copy.json`.
- Restauration : `recovery-g7.json` puis `recovery-g7-final.json`, migrations 0014–0015 appliquées/inversées/réappliquées sur copies, modèles cohérents et sources Onbora/Analysis/registre inchangés. Des tentatives Analysis sont interrompues à la limite de 60 s ; reprise finale réussie avec une borne de 180 s. Puis sauvegardes privées et application de 0014–0015 à la SQLite locale, transport strict maintenu, route inconnue renvoyant 404 ; aucun événement client artificiel publié dans la base active, aucun worker lancé.
- Hooks complets : **488 fichiers backend et 373 fichiers UI examinés**, contrôles d’architecture et de design réussis. Aucun parcours navigateur connecté, fournisseur réel, charge de production ou précision indépendante n’est déduit des tests. La réception d’activation reste fermée tant que son jeton n’est pas configuré.
- Bilan, commandes et limites : `docs/core-ai-v2/ETAPE_7_RESULTATS.md`. L’étape 8 et la mise en production attendent leurs validations propres.

### Core AI V2 — étape 6, orchestration et rendus communs (28 décembre 2026)

- `apps.ai_core.test_account_render_g6` : 21 tests ajoutés. Zéro appel déterministe, sélection par IDs uniquement, première réponse et réparation sous délai commun, JSON invalide, références étrangères, panne, réponse partielle, cache révoqué/retiré/changement catalogue, citation hors sujet, négation/instruction, quantité exacte/unité/sens, blocage de proposition, égalité des cinq objectifs, PDF/devise/null, métadonnées/token/modèle effectif/corrélation, historique copilote réduit aux références et notes éditées non promues en faits par PATCH.
- Suite complète hors ligne : **1 516 tests réussis en 39,113 s**, sur base de test dédiée et connexions externes bloquées. Les anciens tests de contexte/Research sont alignés sur la mise en quarantaine des captures candidates ; les notes humaines restent conservées, sans publication automatique comme faits G2. La lecture d’un briefing peut créer des données dérivées et AIRun ; elle ne modifie ni CRM ni briefing généré V1. Les tests d’absence de N+1 sur les listes sont conservés.
- Flutter : **21 tests réussis**, dont trois nouveaux tests du dossier canonique (statuts/sources/versions/limites, état vide et devise conservée). Analyse ciblée sans anomalie sur les widgets, le repository et les tests concernés.
- Web : `npx tsc --noEmit`, `npm run build` et lint de `CanonicalAccountPanel`, `KamBriefingView`, `KamPreCallView` réussis. Le lint de `CopilotChatView` reste à **20 erreurs et 2 avertissements**, strictement identiques en règle/message à `e46b902` ; ce fichier n’est pas déclaré au vert. Preuve : `docs/core-ai-v2/copilot-g6-lint-baseline.json`.
- Contrats : 12 contrôles structurels G0 et contrats Research/G2 vérifiés ; exports G5 et nouvel export exécutable `render.g6.v1` sans dérive.
- `scripts/verify_account_render_g6_copy.py` : **1 341 comptes et décisions**, références de sources valides, comparaison des cinq objectifs sur **20 comptes**, aucune recommandation éligible dans ce portefeuille, zéro appel réseau/fournisseur ; durée totale 80,27 s. Cette boucle n’est pas une mesure de précision commerciale ni un test de charge.
- `scripts/verify_core_ai_v2_recovery.py` : migrations 0012–0013 sur copies, retour arrière puis seconde application, modèles sans dérive, sources et registre de suppression Analysis inchangés. Après réussite, sauvegarde privée et migration de la SQLite locale, transport strict conservé et route authentifiée G6 vérifiée par client Django avec statut 200. Aucun déploiement/redémarrage de production.
- PDF : extraction des assertions et rendu Poppler inspecté visuellement, sans débordement sur le document de contrôle interne. Aucun parcours navigateur connecté de production n’est attesté.
- Bilan et limites : `docs/core-ai-v2/ETAPE_6_RESULTATS.md`. Les règles conservatrices de support ne remplacent pas la revue experte du corpus indépendant ; les réserves G0 restent ouvertes.
- Hooks complets : **474 fichiers backend et 368 fichiers UI examinés**, contrôles d’architecture/design réussis. Vérification `makemigrations --check --dry-run` sans dérive.

### Core AI V2 — calendrier radar et poursuite de G0 (28 décembre 2026)

- `kam.test_seed_portfolios.RadarSnapshotCalendarTests` : idempotence des IDs et dates du seed en Europe/Paris et America/New_York, à cheval sur le jour UTC/local et les deux changements d'heure ; réutilisation d'un snapshot le même jour local ; création au lendemain local.
- Ces trois tests reproduisent le défaut avant correction (six échecs avec sous-cas), puis passent après alignement du calendrier local du seed et de la recherche journalière du service radar. Le test existant d'idempotence est conservé.
- Suites radar/seed/lecture : 22 tests réussis. Suite complète hors ligne : 1 394 tests réussis en 31,045 s. L'échec initial reste documenté ci-dessous comme état historique.
- `scripts/verify_core_ai_v2_recovery.py` : sauvegarde/restauration sur copies isolées uniquement, vérification du graphe de migrations et de l'absence de dérive de modèles Onbora ; restauration applicative Analysis avec suppression postérieure à la sauvegarde rejouée et contrôle du maintien en pause. Rapport : `docs/core-ai-v2/recovery-local.json`.
- Contrôle local des données radar : 465 snapshots pour 465 couples compte/jour Europe/Paris ; aucun doublon journalier à supprimer. L'unicité transactionnelle en cas d'écritures concurrentes reste hors du correctif calendrier.
- Le périmètre retenu est un seul MSP par instance ; contrats et matrice d'accès documentent cette résolution côté serveur. Le corpus doublement annoté et la validation de l'exploitation cible restent ouverts.

### Core AI V2 — état initial de l'étape 0 (27 décembre 2026)

- Plan validé : `PLAN_IMPLEMENTATION_CORE_AI_V2.md` ; résultats détaillés et limites : `docs/core-ai-v2/ETAPE_0_INVENTAIRE.md`.
- Suite complète sur `onbora.test_settings`, fournisseur `fake`, connexions externes bloquées : 1 391 tests exécutés, un échec dans `apps.kam.test_seed_portfolios.KamPortfolioSeedTests.test_seed_is_idempotent_and_preserves_existing_accounts` (snapshots radar 80 → 160 au second seed). État initial à résoudre, pas un résultat au vert.
- Reprise des suites ciblées de l'audit Core : 98 tests réussis. Tests Django sur base dédiée ; aucune mesure de précision métier ni de performance fournisseur déduite de ces tests.
- Contrats préparatoires : schéma Draft 2020-12 valide, 15 définitions et 10 assertions positives/négatives réussies (`docs/core-ai-v2/contract-validation.json`). Aucun branchement runtime.
- Outil d'inventaire : contrôle sur base isolée du maintien des octets source, de l'accès en lecture seule, des agrégats et de l'absence de contenu client brut dans le rapport.
- Contrat Research V2 Core/Analysis : égalité structurelle des exports vérifiée. Audits complets : 430 fichiers Python et 364 fichiers UI examinés, sans anomalie signalée par les hooks existants.
- Évaluation commerciale : 24 cas de contrat FR/EN préparés, tous en attente de double revue. Le corpus indépendant de 150–300 décisions annotées, les tests de charge et les validations de restauration restent à réaliser. G0 non franchi.

### Core AI, contexte de compte et hypothèses étayées — 12 novembre 2026

- `apps.ai_core.test_account_context` : import du registre, CRM, parc et historique lus par
  le briefing ; invalidation du cache au changement des données et préservation des corrections humaines.
- Aucune anticipation sur le seul secteur, l’effectif, le nombre de sites ou un parc non renseigné ;
  une hypothèse doit être enregistrée et reliée à des faits attribuables par identifiants de preuve.
- Index dynamique partagé alimenté par les imports CRM, les seeds et les recherches terminées ;
  texte du vecteur issu du même contexte que le Core AI, sans connectivité ou effectif inventés.
- Rafraîchissement entre processus, normalisation des accents, reconnaissance des identifiants `account-` ;
  les recommandations ne prouvent pas qu’un service est installé.
- Gemini : modèle configuré respecté, statut d’inférence explicite, un seul modèle de repli sur 404/503
  dans le budget global ; aucun cumul d’appels sur 429, erreur d’authentification ou timeout.
- Comparatif avec effectifs absents sans exception ; suppression des recommandations Web ajoutées
  automatiquement lorsque la réponse du moteur est vide et des anciens badges de score sur les fiches importées.
- Suites ciblées : 110 tests backend. API Analysis : 48 tests de collecte/recherche incluant un vrai
  serveur HTTP local avec `Connection: close`, maintien du socket pendant la lecture du corps et du délai global.

### Comptes nommés du registre et intégration KAM — 11 novembre 2026

- Émetteur : dix tests sur les noms du manifeste, absence de contacts ou montants
  inventés, identité stable et exclusion des références CRM des leads du même lot.
- Récepteur : prise en charge des références de manifeste sans UUID Company inventé.
- Parcours KAM : affectation des comptes CRM, découverte des leads, ajout au portefeuille,
  isolation entre KAM, favoris et dates conservés au rejeu, rattachement des anciens imports.
- Les marqueurs et filtres d’origine sont absents des interfaces ; la traçabilité reste interne.

### Import CRM et leads Onbora Analysis — 11 novembre 2026

- `sales.test_seed_import` : 12 tests sur l’authentification administrateur, le mapping,
  les routes v1, les rejeux, les changements de profil et la préservation du suivi commercial.
- Contrainte unique d’identité et transaction atomique ; refus des collisions avec les
  fiches CRM existantes et rollback intégral en cas d’échec.
- Leads conservés séparément des données CRM confirmées ; provenance, noms complets et
  sources conservés, sans qualification ni parc installé inventé.
- Émetteur Onbora Analysis : 8 tests autonomes couvrant lecture source seule, CLI,
  export déterministe, identité stable, reprise HTTP et absence de doublons au rejeu.
- Échange HTTP complet sur une base isolée : 20 fiches envoyées deux fois par le
  script émetteur avec un jeton administrateur ; 20 entreprises et 20 fiches CRM au total.

Dernière mise à jour : 18 juillet 2026

Ce document répertorie tous les tests unitaires et d'intégration à écrire et à valider pour garantir la stabilité et la sécurité d'Onbora.

---

## 1. Module d'Authentification & Comptes (`backend/accounts`)

Ces tests doivent être écrits dans le fichier `backend/accounts/tests.py`.

### 1.1 Tests du Modèle Utilisateur (`User`)
*   **Test : Création d'utilisateur par défaut**
    *   *Attendu* : Un utilisateur est créé avec succès. Le rôle par défaut est `CLIENT_B2B`.
*   **Test : Création d'utilisateur avec rôle spécifique**
    *   *Attendu* : Un utilisateur avec le rôle `KAM` est créé. Les champs `phone` et `company_name` sont correctement enregistrés en base.
*   **Test : Création de superutilisateur**
    *   *Attendu* : Le superutilisateur est créé avec `role = 'ADMIN'`, `is_staff = True`, et `is_superuser = True`.

### 1.2 Tests des API d'Authentification
*   **Test : Inscription (`POST /api/auth/register/`)**
    *   *Attendu (Succès)* : L'envoi de données valides (username, email, password, role, company_name) crée l'utilisateur, associe et retourne un token d'authentification valide, ainsi que les détails du profil.
    *   *Attendu (Échec)* : L'envoi sans mot de passe ou sans nom d'utilisateur retourne une erreur `400 Bad Request`.
    *   *Attendu (Échec)* : L'inscription avec un nom d'utilisateur déjà pris retourne une erreur `400 Bad Request`.
*   **Test : Connexion (`POST /api/auth/login/`)**
    *   *Attendu (Succès)* : Des identifiants valides retournent un code `200 OK`, un jeton (token) et les détails de l'utilisateur (rôle compris).
    *   *Attendu (Échec)* : Des identifiants erronés retournent une erreur `400 Bad Request` avec un message d'erreur d'authentification.
*   **Test : Récupération du profil actuel (`GET /api/auth/me/`)**
    *   *Attendu (Succès)* : Une requête authentifiée (avec header `Authorization: Token <token>`) retourne les informations de l'utilisateur connecté avec un code `200 OK`.
    *   *Attendu (Échec)* : Une requête non authentifiée retourne un code `401 Unauthorized`.

---

## 2. Module d'Authentification Frontend (`frontend/src`)

Ces tests ou validations concernent les fonctionnalités d'authentification côté client.

### 2.1 Contexte d'Authentification (`AuthContext`)
*   **Test : Initialisation de l'état**
    *   *Attendu* : Au démarrage, l'application vérifie si un jeton existe dans le `localStorage` ou dans les cookies.
*   **Test : Connexion (Login)**
    *   *Attendu* : L'appel de la fonction de connexion stocke le jeton et les infos utilisateur dans l'état et le `localStorage`, puis redirige vers la route du rôle correspondant.
*   **Test : Déconnexion (Logout)**
    *   *Attendu* : L'appel de la déconnexion efface le jeton de l'état et du stockage, et redirige vers `/login`.

### 2.2 Protection des Routes (Route Guards / Middleware)
*   **Test : Accès invité (Guest Guard)**
    *   *Attendu* : Un utilisateur non connecté tentant d'accéder à `/client`, `/sales`, `/kam` ou `/admin` est automatiquement redirigé vers `/login`.
*   **Test : Redirection après connexion**
    *   *Attendu* : Un utilisateur connecté tentant d'aller sur `/login` est redirigé vers son espace dédié.
*   **Test : Contrôle d'accès basé sur les rôles (RBAC)**
    *   *Attendu* : Un utilisateur connecté avec le rôle `CLIENT_B2B` tentant d'accéder à `/kam` ou `/sales` reçoit une page "Accès Interdit" ou est redirigé vers `/client`.

---

## 3. Module de Découverte & Qualification B2B (`backend/discovery`)

Ces tests sont écrits dans `backend/discovery/tests.py`.

### 3.1 Tests des API de Découverte
*   **Test : Initialisation de conversation (`POST /api/discovery/conversations/`)**
    *   *Attendu* : Génère une nouvelle session de chat et retourne le premier message d'accueil de l'IA ainsi qu'un profil d'extraction vide.
*   **Test : Envoi de messages & qualification (`POST /api/discovery/conversations/<id>/messages/`)**
    *   *Attendu* : L'envoi de messages enrichit le profil d'extraction (secteur, taille, outils, problèmes). Une fois le profil complété, la conversation bascule à l'état qualifié (`is_qualified = True`).
*   **Test : Transmission KAM (`POST /api/discovery/conversations/<id>/transmit/`)**
    *   *Attendu* : Une conversation qualifiée peut être transmise au KAM, créant automatiquement un dossier prospect et son Business Twin associé.

---

## 4. Module Espace KAM (`backend/kam`)

Ces tests sont écrits dans `backend/kam/tests.py`.

### 4.1 Tests des API KAM
*   **Test : Sécurité des endpoints (RBAC)**
    *   *Attendu* : Les requêtes sans authentification ou provenant d'utilisateurs avec les rôles `CLIENT_B2B` ou `SALESPERSON` reçoivent un code `403 Forbidden` ou `401 Unauthorized`. Seuls les rôles `KAM` et `ADMIN` ont accès.
*   **Test : Liste et filtre des dossiers (`GET /api/kam/dossiers/`)**
    *   *Attendu* : Retourne la liste unifiée des prospects qualifiés (inbound et outbound), triés par date décroissante. Supporte le filtrage par statut (`status=NEW`, etc.).
*   **Test : Détails et Mise à jour (`GET` / `PATCH /api/kam/dossiers/<id>/`)**
    *   *Attendu* : Permet de lire et de mettre à jour le statut, d'ajouter des notes internes, et d'affecter un KAM au dossier.
*   **Test : Récupération du Business Twin (`GET /api/kam/dossiers/<id>/business-twin/`)**
    *   *Attendu* : Retourne la proposition d'état cible (avant/après), les services MSP associés, et la roadmap de transition.

---

## 5. Module Commercial & Visites (`backend/sales`)

Ces tests sont écrits dans `backend/sales/tests.py`.

### 5.1 Tests des API Prospecteur
*   **Test : Recherche & Mocking d'entreprise (`GET /api/sales/enterprises/search/`)**
    *   *Attendu* : Recherche les entreprises par nom. Si aucune entreprise n'existe avec ce nom, elle est automatiquement créée et pré-remplie avec des données simulées selon le secteur d'activité détecté.
*   **Test : Brief pré-visite (`POST /api/sales/visit-preparations/`)**
    *   *Attendu* : Génère un brief avec les hypothèses de pitch, les objectifs de réunion et les questions d'accroche clés.
*   **Test : Rapport post-visite & analyse de mots-clés (`POST /api/sales/visit-reports/`)**
    *   *Attendu* : Enregistre le compte-rendu textuel de la réunion et en extrait automatiquement les besoins spécifiques (ex: HDS, standard téléphonique) en fonction des mots-clés du transcript.
*   **Test : Transmission Outbound au KAM (`POST /api/sales/visit-reports/<id>/transmit/`)**
    *   *Attendu* : Crée le dossier prospect et son Business Twin dans le workspace du KAM, avec le statut `NEW`.

---

## 6. Passerelle d'Intégration & Mocks (`backend/sales/integrations`)

Ces tests sont écrits dans `backend/sales/tests.py`.

### 6.1 Tests du Client Kaabu CRM (`KaabuClient`)
*   **Test : Authentification OAuth2 & Cache Token**
    *   *Attendu* : Récupère le jeton JWT, le conserve dans le cache Redis/Django, et bascule en mode résilient local si l'API est indisponible.
*   **Test : Recherche & Déduplication Multi-Niveaux**
    *   *Attendu* : Calcule des scores de similarité exacts : SIREN (100%), Domaine Web (95%), et Levenshtein / Jaro-Winkler (> 70%).

### 6.2 Tests du Récepteur Webhook ArrowSphere (`ArrowSphereWebhookView`)
*   **Test : Réception du Webhook d'Activation (`POST /api/v1/sales/integrations/arrowsphere/webhook/`)**
    *   *Attendu* : Accepte les payloads Cloud (Pipedream), met à jour le statut `Enterprise.sync_status = "SYNCED"` et déverrouille les tutoriels d'adoption dans l'espace client.

### 6.3 Test d'Écosystème Boucle Fermée (`scripts/simulate_ecosystem.py`)
*   **Test : Orchestration complète en 4 étapes**
    *   *Attendu* : Exécute le flux bout-en-bout : Onbora ➔ POST Kaabu CRM ➔ ArrowSphere ➔ Webhook POST ➔ Déverrouillage des formations dans l'espace client.



## Portefeuille KAM, churn et upsell

- `kam.test_seed_portfolios` : seed réexécutable sans doublons, préservation des entreprises existantes, quatre combinaisons churn/upsell, compteurs alimentés, API paginée et isolation entre KAM.
- `kam.test_churn_radar` : règles de santé, persistance, snapshots, compteurs et endpoints du radar.
- Navigateur : dashboard limité à six comptes, lien Voir tout sans fond ni bordure, pagination et recherche, onglets conditionnels sur les quatre cohortes, sheets sans bordure, un seul CTA primaire et palette neutre sur admin/KAM office/back office.

## Agenda et pages de rapport de visite (30 septembre 2026)

- `cd frontend` puis `node --test tests/backofficeReport.test.mjs` : six tests couvrent la séparation des identifiants des rapports et formulaires, le retour à la page source, la conservation des synthèses, besoins, objections, actions, emails, transcriptions et réponses au questionnaire, le score zéro, les URL directes et les rapports introuvables.
- Navigateur KAM : six rendez-vous par page, filtres et recherche réinitialisant la pagination, dernière page désactivée, navigation au clavier et affichage à 390 px.
- Navigateur KAM Office : ouverture et rechargement d'une page de rapport, onglets et retour à la liste, absence de fenêtre modale, menus scoring et churn retirés.
- Navigation KAM, KAM Office, administrateur et back-office : élément actif en bleu primaire. Recherche KAM alignée à droite dans l'espace de travail.
- Back-office : vérifier les rapports dictés et les formulaires guidés avec leurs données propres. L'adaptateur est couvert par les tests ; les listes locales ne contenaient aucune visite lors de la vérification navigateur.


## KAM mobile, rapports et conservation de la transcription (30 septembre 2026)

- `cd mobile` puis `flutter test` : 32 tests passent, dont la conservation et la reprise des segments vocaux, les brouillons séparés par utilisateur et réunion, les écritures ordonnées, le payload exact envoyé au backend, la conservation après erreur et le nettoyage après succès, le blocage des générations concurrentes et des réunions vides.
- Navigation : balayage entre onglets, sélection cohérente lors des sauts, conservation de l'état, gestes depuis les bords lorsqu'une carte utilise ses propres gestes. Le parcours Comptes → Agenda → Visites → Rapport est vérifié avec les contrats API.
- Rapports : une action primaire visible, aucune icône, onglets rapport/email/transcription, largeur 320/390/768 px et thèmes clair/sombre. Captures des écrans réels Flutter avec la police SFPro pour la vérification visuelle.
- `flutter analyze --no-pub` : aucune anomalie. `flutter build apk --debug` : compilation Android réussie.
- `cd backend` puis `manage.py test kam.tests kam.test_mobile_appointment_update --noinput` avec base SQLite de test : 22 tests passent. Les nouveaux tests couvrent tous les champs éditables d'un rendez-vous, la validation atomique, l'isolation entre KAM et la conservation en base du texte vocal combiné aux notes.
- Les tests automatisés vérifient le transport et la persistance de la transcription. La reconnaissance d'une voix réelle par le microphone Android/iOS reste à valider sur appareil ; aucun enregistrement réel ni envoi CRM externe n'a été effectué pendant la validation.
# Core AI — corrections du 3 novembre 2026

Comparatif sectoriel — 4 novembre 2026 : `kam.test_comparison_unknown` couvre le parc inconnu des deux côtés, les valeurs par défaut, l’ancienne offre 4G fictive et la reprise du scoring après saisie d’une offre réelle. `kam.test_news_feed` vérifie qu’un ajout au portefeuille ne crée ni connectivité ni offre installée fictives. Exécution avec `--settings=onbora.test_settings --noinput` (SQLite isolé).

| Zone | Vérifications de régression |
| --- | --- |
| Accès | Recherche anonyme refusée, isolation des portefeuilles et des sessions, anciennes sessions non revendicables, GET sans création, réindexation administrateur |
| Validation | Identifiant de session requis, limites numériques invalides/négatives/excessives rejetées en 400 |
| Mémoire | Historique injecté et borné, analyse concurrente rejetée sans perte, ancienne approbation réinitialisée |
| Preuves | Repli sans besoin inventé, fiche technique sans IP fictive, invalidation des anciens brouillons en cache, scoring fondé sur les données |
| Vecteurs | Même espace pour index et requêtes, cache invalidé sur changement, mises à jour visibles entre instances et après redémarrage |
| Délais | Pas de cascade sur quota, modèle de repli limité au temps restant |
| Tâches | File persistante et bornée, demande dédupliquée, bail exclusif/repris, résultats persistés, arrêt après trois échecs, signaux dédupliqués |
| Parcours KAM | Rapport et rendez-vous mobile, PDF technique, radar de churn, rafraîchissement du fil sans lecture des sources réelles dans les tests |

Commande : `venv/Scripts/python.exe manage.py test apps.ai_core kam.tests kam.test_mobile_appointment_update kam.test_news_feed kam.test_churn_radar --settings=onbora.test_settings --noinput` depuis `backend/`.

## Parité KAM Flutter — 4 novembre 2026

| Domaine | Couverture automatisée |
| --- | --- |
| API partagée | Identifiants de comptes, authentification Token, payload de clôture avec voix et notes séparées |
| Portefeuille | Ouverture d’un compte puis analyse réelle, recherche vide, reprise après erreur réseau |
| Rendez-vous | Préparation depuis un rendez-vous, faits et questions renvoyés par le backend |
| Veille | Enregistrement des actions lu/non lu et favori sur les endpoints du web |
| Visite | Rejet du contenu vide, rapport réel depuis des notes, conservation des notes après échec |
| Brouillons | Persistance et isolation par serveur, utilisateur et rendez-vous |
| Mise en page | 320/768 px, clair/sombre, texte agrandi à 130 % |

Commandes depuis `mobile/` : `flutter test`, `dart analyze`, `flutter build apk --debug`. Le microphone et la feuille de partage PDF restent à vérifier sur un appareil Android/iOS. Matrice fonctionnelle détaillée : `mobile/KAM_PARITY.md`.
# Research API v2 — intégration du 4 novembre 2026

Tests `apps.ai_core.test_company_research` : contrat v2, Bearer et absence de
redirections, idempotence locale/distante, réponse POST perdue, suivi GET sans
nouvelle création, accès propriétaire/compte, bail concurrent, échéance, preuves
manquantes, absence de références fabriquées et conservation des corrections KAM.

Parcours reproductible : `scripts/smoke_research_integration.py` utilise le corpus
fictif avec un serveur HTTP et un worker Research séparé, jusqu'au brief Onbora.
Les bases du test sont isolées ; aucun appel fournisseur payant.
# Connexion Dynamics administrateur et parc sectoriel — novembre 2026

- `accounts.test_dynamics_connection` : permissions ADMIN, URL Dynamics contrôlée,
  chiffrement et non-divulgation du secret, conservation du secret à la mise à jour,
  vérification d'identité réelle simulée par mock, refus des succès hors connexion.
- `kam.test_installed_sector` : référentiel partagé avec le comparatif, rattachement
  persistant malgré un nom personnalisé, quantités SIM réelles, exclusion des contrats
  inactifs, validation des champs et suppression du produit.
- Régressions : `kam.test_comparison_unknown`, `kam.test_epic4_dynamics_outbox`.
- Cohérence du parc : une connectivité déclarée et un effectif ne créent aucun produit ;
  sans contrat actif, les métriques et le score restent non renseignés. Un contrat
  fibre seul ne génère aucune flotte SIM, capacité cloud ou disponibilité SLA.
- Base des tests : SQLite isolée via `--settings=onbora.test_settings`.
- `kam.test_physical_appointments` : création en présentiel, rejet des autres formats,
  absence de lien distant enregistré et conservation du format des anciens rapports.
- `kam.test_comparison_identity` : exclusion du compte et de ses fiches dupliquées
  par identité métier, normalisation des noms, identifiants légaux communs, liste de
  pairs dédupliquée et repli sur la moyenne du secteur sans auto-comparaison.
- `sales.test_demo_installed_catalog` : seed catalogue local idempotent, conservation
  des visites/affectations et des produits manuels/CRM, provenance démonstration et
  cohérence des quantités entre le parc installé et le comparatif sectoriel.
- `accounts.test_dynamics_import` : découverte des champs standards/personnalisés,
  ambiguïtés et distinction catalogue/parc, import idempotent des cinq collections,
  valeurs inconnues et devises, conservation des notes/produits locaux, propriétaire
  KAM reconnu par email, permissions et visibilité du portefeuille, checkpoints,
  baux et reprise, fréquence automatique, protection des jetons lors de la pagination.


## Comptes rendus KAM à partir des traces commerciales — novembre 2026

- `kam.test_meeting_reports` : brouillon sans écriture, validation explicite, corrections
  conservées, idempotence, droits d’accès, signature du brouillon et protection de
  l’historique ; aucun changement automatique du statut commercial.
- Sources : notes, messages de suivi, proposition et retour avant-vente. Une proposition
  ou un périmètre technique ne confirme aucun besoin client automatiquement.
- Documents : texte UTF-8, PDF contenant du texte et DOCX, taille maximale 5 Mo,
  extraction sans conservation du fichier, rejet des fichiers illisibles ou non pris en charge.
- `mobile/test/kam_workspace_test.dart` : saisie vide bloquée, absence de microphone,
  notes vers brouillon, relecture et correction avant enregistrement, reprise après erreur.
- Vérifications : SQLite isolée (`onbora.test_settings`), TypeScript, ESLint ciblé,
  analyse Dart et hooks de conformité design/architecture sur les fichiers concernés.

### Analyse Core AI des traces commerciales et présentation en cartes

- `kam.test_meeting_reports` : connexion à la façade Core AI, traitement des notes
  courtes et des propositions, sélection d’extraits présents dans la source, rejet
  des montants/décisions/actions sans preuve et restitution des questions de suivi.
- Le périmètre proposé et les décisions relevées restent distincts des besoins
  confirmés ; les résultats sont relus avant validation et conservés avec leur source.
- Vérification visuelle du formulaire Web dans le navigateur : cartes distinctes,
  disposition adaptative, absence de cartes imbriquées et maintien d’un seul CTA principal.


### Action commerciale des actualités — 10 novembre 2026

- Contrat Core AI : raison de l’intérêt, solution et prochaine action ; conservation des analyses enregistrées et qualification explicite lorsque les informations manquent.
- API `GET /api/kam/feed/<uuid>/commercial-action/` : authentification, rôles KAM/Admin, isolation des portefeuilles, actualité absente, lecture sans mutation et une seule requête ORM.
- Validation : `manage.py test kam.test_commercial_action kam.test_news_feed --settings=onbora.test_settings --noinput` : 17 tests réussis.
- Frontend : contrôle TypeScript, ESLint ciblé et conformité design ; route dédiée en remplacement du lecteur modal.


### Performances de lecture KAM — 11 novembre 2026

- Flux : 3 requêtes SQL, compteurs agrégés et sérialisation incluse ; une lecture vide ne crée plus de données.
- Comptes : 2 requêtes SQL pour 20 comptes, relations préchargées et statut de conversion annoté par EXISTS.
- Résumé : 10 requêtes, nombre constant entre 1 et 20 comptes ; aucun INSERT/UPDATE/DELETE, aucune comparaison détaillée ni écriture de snapshots à la lecture.
- Concordance du nombre d’opportunités avec le détail pour les signaux et le comparatif sectoriel.
- Briefing : lecture du fallback sans persistance ; affichage du dernier état enregistré pendant la recherche asynchrone, sans écraser une édition en cours.
- Client API : tests Node de regroupement des GET simultanés, isolation des sessions, reprise après erreur, invalidation après mutation et annulation indépendante.
- Validation : tests Django ciblés et Core AI, tests Node, TypeScript, ESLint ciblé et build de production Next.js ; hooks design et architecture.
- Mesure serveur sur la base de développement configurée : comptes 14 ms / 2 requêtes, leads 49 ms / 3 requêtes, résumé 137 ms / 10 requêtes. Mesure ponctuelle sans réseau navigateur ni concurrence ; voir `docs/performance_kam.md`.

### Historique commercial par compte et programmation d’actions — 11 novembre 2026

- `kam.test_account_activity` : 19 tests couvrant l’isolation des portefeuilles, les rôles,
  les comptes absents, la validation des dates, des résultats et des lieux de visite.
- Reprise des visites, comptes rendus et événements existants, y compris ceux des anciens KAM ;
  lecture sans écriture et sans doublon entre rendez-vous, action programmée et compte rendu.
- Programmation d’une action ; création atomique d’un rendez-vous physique pour une visite ;
  réalisation et annulation avec résultat/motif obligatoire, horodatage et auteur conservés.
- Clôture immuable, rejeu identique sans changement d’horodatage, cohérence avec les statuts
  de l’agenda, visite en cours et clôture depuis le parcours de compte rendu.
- Lecture constante de 5 requêtes SQL avec plusieurs actions/rapports et utilisateurs ;
  absence de chargement des transcriptions brutes pour la liste d’activité.
- Vérification Web : onglet Historique indépendant du chargement du briefing, états vide,
  chargement, erreur et confirmation ; formulaire accessible avec date locale, types d’action,
  interlocuteur, lieu conditionnel et résultat ; TypeScript, ESLint ciblé, build Next.js et hooks.

### Simplification de l’historique du compte — 11 novembre 2026

- L’écran affiche seulement les actions passées ; suppression du sous-titre et de la programmation.
- Un bouton « + » accessible ouvre la consignation dans une modale native : focus contenu,
  fermeture par croix, Annuler ou Échap, retour du focus et défilement interne sur petit écran.
- Le formulaire enregistre uniquement des actions réalisées, avec date passée et résultat obligatoire ;
  les informations saisies sont conservées lors d’une erreur et la fermeture est bloquée pendant l’envoi.
- Vérifications : TypeScript, ESLint ciblé et hook design sur les deux composants modifiés.
# Import du registre Analysis et préparation commerciale — novembre 2026

- `apps.ai_core.test_analysis_snapshot` : lecture seule, audit sans écriture,
  identité stable, relance idempotente, maintien des affectations et éditions,
  références de preuves résolues après fusion et exclusion des identités ambiguës.
- `apps.ai_core.test_account_context` : activité et faits publics dans les briefs,
  dates/montants CRM, questions et offres conditionnelles du catalogue, aucun besoin
  affirmé à partir du seul secteur, aucun jumeau pour un dossier incomplet.
- Non-régression : import Dynamics, seed et visibilité KAM, comparaison avec parc
  connu ou inconnu ; build Next.js, ESLint et contrôles design/architecture.

### Contacts et navigation du flux KAM — 15 décembre 2026

- `kam.test_commercial_action` vérifie la restitution du téléphone et de l’e-mail, la source des coordonnées issues de la recherche et l’exclusion des coordonnées sans preuve.
- `kam.test_news_feed` vérifie le filtre selon la ville du KAM, le flux complet, le repli pour les profils sans ville et la pagination après le tri des leads avec photo.
- Vérification Web sur le profil KAM de Kinshasa. Passage à la page suivante, retour à la première page avec « Tous les signaux » et liens de téléphone, d’e-mail et de site web distincts dans une fiche.

### Recommandations du Core AI dans les nouveaux leads — 15 décembre 2026

- `kam.test_lead_offer_analysis` vérifie le traitement des leads ouverts, la conservation de la source, la relance sans réécriture et le recalcul lorsque l’activité change.
- `kam.test_commercial_action` vérifie les recommandations du catalogue et la restitution des informations permettant de les qualifier.
- Vérification Web sur la carte et la fiche de SANRU. Les offres, les éléments relevés et les questions de qualification sont visibles.

### Core AI V2 — étape 1 P0 — 28 décembre 2026

- `apps.ai_core.test_p0_trust` : 27 tests couvrant admission et SQL JSON sans marqueur, montants/probabilités inconnus, caches antérieurs, briefing vide, santé inconnue sans snapshot, absence d'upsell automatique, accès négatifs, homonymes, révocation avant application, corrélation serveur, dégradation fournisseur, journal humain idempotent, neutralisation et restauration des anciens signaux.
- Tests existants adaptés aux invariants P0 : parc exclu, radar et calendrier, accès explicite/automatique aux comparatifs, signaux neutres, pagination opérationnelle et performance constante des lectures (10 requêtes).
- Suite backend complète hors ligne : 1 421 tests réussis, base dédiée, aucune connexion fournisseur externe. La suite ne mesure pas la précision commerciale ni la disponibilité d'Analysis.
- Web : TypeScript, ESLint ciblé (8 fichiers), build Next.js et audits design/architecture réussis. Aucune revue visuelle navigateur revendiquée.
- Flutter : `kam_ai_null_contract_test.dart`, `kam_workspace_test.dart`, `kam_layout_test.dart` : 18 tests réussis ; valeurs `null` non converties en zéro/probabilité et libellé d'inconnu.
- Migrations et restauration : sept migrations sur copie, rollback aux migrations d'origine puis seconde application, graphes cohérents, aucune dérive de modèles, comptages applicatifs conservés et sources inchangées. Rapport : `docs/core-ai-v2/recovery-p0.json`.
- Réserves G0 et limites de validation : `docs/core-ai-v2/CADRAGE_P0.md` ; bilan détaillé : `docs/core-ai-v2/ETAPE_1_RESULTATS.md`.

### Core AI V2 — étape 2, dossier et preuves — 28 décembre 2026

- `apps.ai_core.test_dossier` : 35 tests, dont deux connexions concurrentes réelles, homonymes, offsets Unicode, références inter-comptes, unités et compteurs entiers, confirmations client, contre-preuves présentes dans le snapshot, contradictions et temporalité, révisions immuables, conflits optimistes et rollback transactionnel.
- Catalogue/version/alias exacts, parc non confirmé par une recommandation ; accès API anonyme/inter-KAM refusé et nouvelle vérification après réaffectation pendant assemblage.
- Backfill en vérification puis relancé, correction humaine préservée, statut de revue legacy distinct d'une preuve documentaire ; lectures en nombre constant de requêtes avec plusieurs preuves.
- Retrait et expiration de sources multiples, registre indépendant, historique fermé, non-résurrection d'une sauvegarde ancienne, rejeu idempotent et refus d'un registre obligatoire absent. Les registres de tests sont isolés des fichiers applicatifs.
- Suite complète : **1 456 tests backend réussis**, 30,638 s ; aucun problème Django. Contrats : 12 contrôles structurels et export runtime sans dérive. Aucune modification de modèle non migrée.
- Audits complets : architecture 449 fichiers, design 365 fichiers ; `git diff --check` réussi. Couche backend additive, aucune nouvelle revue visuelle ni nouveau build Web/mobile revendiqué dans ce lot.
- Copie locale : huit tables G2 ajoutées, migrations inversées/réappliquées ; backfill de 1 341 comptes, 7 052 records et 1 341 snapshots ; second passage sans doublon ; lecture/comparaison de tous les dossiers ; tables sources inchangées. Rapport `docs/core-ai-v2/recovery-g2-final.json`.
- Analysis : identité locale et permissions vérifiées, lecture API authentifiée sur copie restaurée et refus anonyme ; admission/collecte fermées. Aucune validation d'un serveur de production.
- Corpus privé : 180 cas préparés, 138 développement/42 test ; annotations indépendantes et arbitrage en attente. Aucun score métier déduit des tests techniques.

### Core AI V2 — étape 3, ingestion — 28 décembre 2026

- 1 463 tests Core réussis en 32,586 s ; sept nouveaux tests d'admission, offsets/empreinte/expiration/URL privée, retrait de source, deux phases HTTP, journal de tentatives, rejeu sans nouvelle collecte et conflit de dossier. Suite ciblée après projection stricte : 33 tests réussis.
- Analysis isolé : 242 tests réussis en 82,553 s, dont export de passages exacts, refus anonyme et absence de document fabriqué à partir d'une découverte. Code livré en patch basé sur `8bf89d2`, commit local `c08a14d`.
- Migration 0010, rollback et seconde application sur copies réussis, sans dérive de modèle ni changement des fichiers sources : `docs/core-ai-v2/recovery-g3.json`.
- Audit stratifié en lecture seule de 180 jobs : 95 faits extraits, 87 par ancien filtre, 46 avec la chaîne documentaire exigée, 84 documents conservés. Aucun appel de collecte ni mesure de précision indépendante : `docs/core-ai-v2/ingestion-g3-audit.json`.
- Audits design/architecture, contrats gelés et `git diff --check` réussis. Le transport additif reste désactivé par défaut jusqu'à installation du fournisseur ; compatibilité historique explicitement suivie.

### Core AI V2 — étape 4, recherche — 28 décembre 2026

- 1 474 tests backend réussis en 31,116 s, dont 11 nouveaux tests BM25/index canonique. Plus de six passages, budget sans découpe de citation, expiration, retrait, réaffectation, index incohérent et contre-preuve hors termes de requête couverts.
- Index parallèle sur copie : 1 341 comptes/révisions, 64 passages, 26 index non vides lus, second passage sans doublon et migration 0011 inversée/réappliquée. Aucun réseau. Rapport `retrieval-g4-copy.json`.
- Microbenchmark technique de 12 requêtes FR/EN : Recall@3/MRR@3/nDCG@3 de 1 pour BM25 et hash lexical sur ces seuls cas ; aucune validation indépendante du corpus métier ni gain de pertinence revendiqué. Dense/RRF/reranking non activés, environnement sans sentence_transformers.
- Extension installée dans le dépôt Analysis local (`d6be37e`), flag strict activé dans la configuration locale après backup/migrations. Route acquisition.v1 authentifiée vérifiée et refus anonyme ; aucun redémarrage de serveur/worker ou déploiement distant attesté.
- Contrats, audits design (366 fichiers) et architecture (460 fichiers), diff et modèles sans dérive vérifiés. Rendus Web/mobile existants sans bascule automatique.

### Core AI V2 — étape 5, qualification et éligibilité — 28 décembre 2026

- Suite complète : 1 495 tests backend réussis en 30,903 s ; après derniers ajustements de comparaisons typées, 21 tests ciblés G5 réussis en 0,692 s.
- Couverture 0/1/partielle, bornes, poids invalides, non-finis, veto, arrondis et finance sans quantité/coût/période ; hypothèse à score observé 100 restant non prête, incompatibilité, zone/prérequis inconnus et booléen distinct d'un entier.
- Parc sous alias empêchant l'acquisition en doublon, besoin contredit/obsolète, dossier vide, unicité/idempotence des adaptateurs, validation humaine journalisée, version d'offre inéligible exclue de l'accord, ancien catalogue/dossier et corruption refusés ; gagné sans signature bloqué.
- Sur copie G2 : 1 341 décisions, toutes LEAD, zéro offre éligible, second passage idempotent et rollback/seconde application 0012. Aucun réseau ; `commercial-g5-copy.json`.
- Restauration/migrations générales : `recovery-g5.json`, sources et registre Analysis inchangés. Aucun schéma applicatif actif modifié dans ce lot.
- Contrats G5 exportés et vérifiés sans dérive ; gel G0 inchangé ; audits architecture 465 fichiers et design 366 fichiers, diff validés. Aucune nouvelle validation visuelle Web/mobile revendiquée.

### Règle de suivi alignée sur le contexte et doublons retirés — 31 décembre 2026

- `apps.ai_core.test_core_workspace` : échéance à 90/91/120/121/180/181 jours, relais interne unique avec puis sans décideur budgétaire, absence d'échange à 60 et 61 jours même avec un rendez-vous prévu, rendez-vous annulé ignoré, information connue reliée à son fait du dossier.
- `apps.kam.test_read_performance` : 16 requêtes constantes pour le portefeuille, dont une pour la cartographie des contacts de tous les comptes.
- Suite complète : 1 728 tests backend réussis ; 14 tests Flutter ciblés réussis ; typage et lint Web sans erreur ; audits design et architecture réussis ; onglet « Faits & Vigilance » de Rawbank vérifié à l'écran.

### Capture structurée des comptes rendus — 31 décembre 2026

- `apps.ai_core.test_field_capture` : fournisseur, fin de contrat, nombre de sites, débit, budget mensuel et motif de refus lus dans une phrase ; valeurs ambiguës, niées, passées ou hors sujet écartées ; correction hors format refusée ; valeur étayée identique à sa phrase ; page du compte et suivi mis à jour seulement après relecture.
- `kam_field_review_test.dart` : correction d'un nombre et d'un motif codé, champs non relevés annoncés.
- Parcours web vérifié à l'écran sur une copie de la base : compte rendu, relecture, enregistrement, page du compte.
