# Core AI — convergence et interfaces

Le centre Intelligence commerciale est accessible depuis les menus KAM, administration, back-office et KAM Office, aux routes `/kam/core`, `/admin/core`, `/backoffice/core` et `/kamoffice/core`. Il propose recherche et pagination des comptes, compteurs sourcés, dossier de référence, prochaine action, risque observé, revues terrain et état de l’historique commercial.

Les panneaux existants du briefing, du copilote et du parcours Sales utilisent le même dossier. Le mobile KAM affiche la synthèse dans la fiche du compte. La priorisation et le radar commercial KAM délèguent aux projections canoniques, sans réutiliser leurs anciens caches de scores. Les API de scoring, radar et enrichissement acceptant un identifiant de compte délèguent au dossier commun. Les fiches techniques sont reconstruites depuis les recommandations autorisées.

Le copilote vocal Sales ne contacte plus l’ancien service HTTP et ne crée plus de tarifs ou de score de conclusion à partir de mots-clés. Le mobile n’invente plus d’offres en cas d’erreur réseau et remplace les anciennes offres par la réponse actuelle. Les inconnues restent nulles. Le contrôle d’accès intervient avant création d’une session ; les anciens tests autorisant un compte non affecté ont été remplacés par des contrôles de refus.

Les parcours sans compte lié (découverte conversationnelle, extraction et transcription) conservent leurs contrats Core existants. Les autres projections historiques, tableaux et écrans de gestion restent des adaptateurs ; cette livraison ne prétend pas supprimer tous les contrats V1 ni convertir tous les écrans métier en nouveaux écrans. Aucune activation du déploiement G9 ou de la collecte G10 n’est effectuée.

Vérification backend : **1 717 tests réussis**, dont six nouveaux tests du workspace. Build Web et typage validés ; analyse Flutter ciblée sans erreur. Audits complets : 532 fichiers Python et 382 fichiers UI. Aucun changement de schéma de base de données.

Sur la base locale : les deux endpoints authentifiés de portefeuille et de compte répondent 200. Le périmètre contient 1 341 comptes, un dossier actuellement lisible dans la lecture groupée initiale, zéro fait étayé et zéro besoin confirmé. Ces chiffres sont le résultat constaté, sans annotation ou faux résultat ajouté. Les dossiers absents peuvent être constitués à l’ouverture autorisée d’un compte, selon le mécanisme existant. Voir `core-workspace-local.json`.

G9 reste soumis à ses preuves réelles et à l’accès Render ; aucune mise en production n’est attestée. G10 reste non prédictif et sa collecte est désactivée. Les résultats de ce lot attendent leur admission dans l’historique conformément à `agent.md`.

## Suite du 31 décembre 2026 : suivi unique, cartes et dossiers constitués

Les chiffres de la section précédente décrivent l'état avant cette suite.

- **Politique de suivi `tracking.v1`** (`account_tracking.py`) : portefeuille, radar, risques, renouvellements, comptes sans action et dossier lisent la même règle. Signaux : paiement, incidents, difficultés, échéance à 90 jours ou dépassée, absence d'échange depuis plus de 60 jours. Critique : deux signaux majeurs et échéance à 30 jours ou dépassée. Élevé : deux signaux majeurs, ou un signal majeur et une échéance proche. À surveiller : tout autre signal. Le score de santé sur 100 n'est plus affiché. **Cette règle reste à valider par le métier.** Une preuve validée peut relever le niveau, jamais le baisser.
- **Dossiers locaux** : 1 341 comptes sur 1 341 constitués par `backfill_account_dossiers`, après sauvegarde dans `backend/private/`. 5 000 informations déclarées, 226 informations publiques à valider sur 105 comptes, 6 services installés, 0 besoin confirmé, 0 offre éligible.
- **Web** : cartes Prochaine action, Points à compléter, Profil, Informations publiques à valider, Compréhension de la décision, Dossier de référence, Validation terrain et Historique ; filtres par urgence. Raccordés : portefeuille KAM, briefing, risques, renouvellements, radar, qualification, KAM Office et back-office. Les remises, engagements de service et offres par défaut inscrits en dur dans les fiches ont été retirés.
- **Mobile** : carte et écran Intelligence commerciale, dossier enrichi dans la fiche KAM, version courte dans la préparation de visite Sales.
- **Vérifications** : 1 719 tests backend, 42 tests Flutter, build et typage Web, audits design et architecture réussis. Cinq tests de recherche supposent `ONBORA_RESEARCH_ACQUISITION_ENABLED=false` et échouent si la configuration locale l'active.
- **Reste hors du Core** : la liste des opportunités de vente additionnelle provient encore du comparateur et des actualités ; `sync_service.py` écrit encore les anciens champs de score ; les totaux KAM Office et back-office utilisent un périmètre différent (503 contre 449, 921 contre 892).

## Règle de suivi alignée sur le contexte (`tracking.v2`)

Remplace `tracking.v1`. Le niveau suit les trois règles déjà admises pour le radar explicable (`SignalRuleEvaluator`, `onbora_context.md`) :

| Règle | Critique | À surveiller | Préparation |
|---|---|---|---|
| Échéance du contrat | 90 jours ou moins, ou dépassée | 91 à 120 jours | 121 à 180 jours |
| Un seul relais interne, sans décideur budgétaire | Oui | | |
| Aucun échange depuis plus de 60 jours | | Oui, même si un rendez-vous est prévu | |

Paiement, incidents et difficultés restent affichés. Seuls, ils ne dépassent pas « Élevé » (deux signaux majeurs). Ce complément n'est pas décrit dans le contexte. Un rendez-vous annulé ne compte plus comme un échange.

## Correction du 31 décembre 2026, à la demande de l'utilisateur

La page « Intelligence commerciale », ses entrées de menu, sa carte du portefeuille KAM et KAM Office et son équivalent mobile sont retirés ; les sections précédentes qui les décrivent sont historiques. Les informations individuelles sont sur la page de chaque compte, ouverte depuis Comptes : « Synthèse & Solutions » (suivi, questions, profil, informations publiques) et « Faits & Vigilance » (décision, dossier de référence, validation terrain).

## Capture structurée des comptes rendus

Suite à la note de cadrage de décembre 2026 (« consommateur de texte » ou « producteur de données structurées »). `domain/field_capture.py` lit six champs normalisés dans un compte rendu KAM : fournisseur actuel, fin du contrat, nombre de sites, débit nécessaire, budget mensuel, motif de refus (liste codée). Chaque valeur est proposée avec sa phrase d'origine et n'entre dans le dossier qu'après relecture. La fin de contrat relue remplace celle de la fiche dans le suivi.

Limites : règles en français, une valeur par champ et par compte rendu ; les visites des commerciaux terrain ne passent pas encore par cette capture ; pas encore de vue d'ensemble des motifs de refus ou des fournisseurs.
