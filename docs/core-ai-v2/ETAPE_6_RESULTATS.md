# Étape 6 — orchestration et restitutions communes

Livraison locale du 28 décembre 2026, à partir de `e46b902`. Responsable technique et arbitrage : assistant, selon la délégation de l’utilisateur. Les résultats de l’étape 5 sont admis dans `onbora_context.md` avec son accord explicite. Les nouveaux résultats ci-dessous attendent leur admission ; aucune étape 7 n’est engagée.

## Comportement livré

`services/account_render.py` produit l’enveloppe exécutable `render.g6.v1` : contrôle d’accès, lecture du snapshot G2, décision G5, vérification des assertions, contexte BM25 si demandé, sélection structurée facultative, contrôle final des versions et des droits, métadonnées AIRun, restitution. Le premier accès à un compte sans snapshot réalise le backfill conservateur G2 ; il crée des données dérivées et une trace, sans modifier le CRM ni persister un briefing généré V1. Les lectures de listes de comptes ne déclenchent pas cette orchestration par ligne.

La voie déterministe ne fait aucun appel fournisseur. La voie facultative `use_model=true` donne au modèle au plus 20 assertions existantes de 1 000 caractères chacune, avec statut et date. Le modèle sélectionne uniquement des IDs ; il ne rédige ni faits, ni chiffres, ni qualification. Un premier appel et une seule réparation ciblée partagent un délai maximal de 20 secondes, plafonné par la configuration. Une panne arrête les reprises ; un résultat invalide donne le dossier déterministe avec état dégradé. Une sélection partielle conserve toutes les assertions admises et leurs preuves. L’acquisition reste un job explicite asynchrone ; la fiche disponible reste consultable pendant son actualisation.

Le contrat JSON est exporté depuis les types runtime : [schéma G6](account-render.g6.v1.schema.json). Les contrats G2 `dossier.v2.1` et G5 restent compatibles. Les champs inconnus et les probabilités de conversion restent à `null` ; aucun montant ne provient du chiffre d’affaires ou de la sélection du modèle. Les montants d’offres viennent exclusivement de G5, avec leur devise et leur période. Les libellés d’offres viennent des versions immuables ; un libellé absent est affiché comme référence catalogue, sans reconstitution depuis un catalogue mutable.

## Vérification et blocages

La politique conservatrice `assertion.g6.v1` complète les contrôles G2 d’entreprise, de passage exact, de version, d’origine et de validité temporelle. Elle vérifie les confirmations critiques budget/décideur/échéance/acceptation commerciale/signature, les négations, la présence de la valeur, le sens lexical des quantités et leur unité. Les sources contenant des instructions suspectes sont écartées des assertions rendues. Une citation existante hors sujet ne valide donc plus un budget. Un besoin confirmé doit être soutenu par son passage client exact ; les captures legacy candidates ne deviennent pas des faits par lecture d’un ancien cache.

Un échec retire l’assertion du rendu, bloque la qualification courante, suspend les scores observés concernés et rend les offres inconnues/non préparables. L’approbation humaine passe par la même barrière. La politique est volontairement restrictive : une formulation valide inhabituelle peut demander une revue. Ce contrôle par règles ne constitue pas une preuve de compréhension sémantique générale, ni une mesure de précision sur un corpus indépendant.

Le cache de 60 secondes contient des IDs de sélection uniquement. Sa clé inclut instance, utilisateur/rôle, objectif, empreinte du dossier, décision, catalogue, politique, prompt, schéma et modèle. L’accès, les sources, les versions et l’actualité de la décision sont relus même sur cache hit. Un retrait de source, une réaffectation de portefeuille ou une nouvelle version du catalogue empêche une réutilisation abusive.

## Surfaces raccordées

- Routes authentifiées `GET/POST /api/ai/dossiers/<id>/render/` et `GET .../render.pdf`, également sous `/api/v1/ai/`. Les réponses portent `Cache-Control: private, no-store` ; les PDF exposent la version du dossier et l’ID de décision.
- Brief avant-visite KAM : enveloppe canonique et adaptateur V1 des faits, besoins, questions et recommandations. Les anciennes suggestions et qualifications générées ne réapparaissent pas comme recommandations admises. GET, PATCH et PUT servent cette enveloppe ; l’enregistrement des notes ne déclenche plus une génération libre. Les notes humaines restent modifiables et sont conservées séparément, en attente de publication dans le dossier via le parcours de validation de l’étape 7.
- Copilote lié à un compte : mêmes services G2/G5, carte Web rechargeant le dossier avec les droits actuels. Les nouveaux messages ne recopient pas les passages sources dans `action_result` : ils conservent compte/version/décision. Le replay des anciens briefs de compte sert également des références plutôt que leurs anciennes assertions. Les conversations sans compte identifié conservent leur contrat de compatibilité ; elles n’autorisent aucune proposition G5.
- Fiche entreprise Web et préparation avant-visite : composant commun avec chargement skeleton, erreur/reprise, dossier vide, état dégradé, besoins/statuts, sources datées, informations manquantes et offres éligibles.
- Flutter : même enveloppe, mêmes faits, montants/devises, décision et limites ; affichage immédiat du dossier disponible pendant la recherche. Les données CRM d’identité et les documents historiques restent des documents déclaratifs, pas une nouvelle preuve de qualification.
- Exports PDF de compte et route historique d’export avant-visite : faits, statuts, sources, limites, qualification et offres du même bundle. L’ancien export technique automatique sert désormais ce dossier validable ; les spécifications d’installation détaillées ne sont pas inventées. Les rapports de visite historiques ne sont pas réécrits.
- Ancienne route pré-call : `enterprise_id` permet d’appeler l’adaptateur canonique ; les anciennes entrées conversationnelles sans identifiant restent compatibles et distinctes d’une décision de compte.

Les adaptateurs de recommandations de compte G5 restent la source de décision. Les travaux radar, comparatif et analytics restent à l’étape 8 ; le parcours d’édition/validation terrain à l’étape 7.

## Exécutions, migrations et reprise

Migration additive `0013` : AIRun reçoit versions de prompt/schéma/catalogue/dossier, références d’entrée/sortie, tokens disponibles, coût/devise nullable et mode de repli. Le modèle effectivement retourné et les compteurs fournisseur disponibles sont consignés sur les appels ; la restitution parent et ses appels partagent une corrélation. Les coûts sans tarif fiable restent inconnus, jamais zéro par défaut. Aucun prompt, secret, passage client ou corps fournisseur n’est ajouté au registre.

[Restauration sur copies](recovery-g6.json) : les octets des deux bases sources et le registre de suppression Analysis sont restés inchangés. Migrations 0012–0013, contrôle de dérive, retour arrière puis seconde application réussis. Suppression postérieure à la sauvegarde et maintien en pause de la restauration Analysis vérifiés.

[Vérification locale](local-g6-verification.json) : après sauvegarde privée de la SQLite du workspace, 0012 et 0013 sont appliquées ; aucune migration restante, transport strict toujours actif, route vérifiée via client Django avec statut 200. La sauvegarde est sous `backend/private/before-g6-*.sqlite3`, non versionnée. Aucun serveur de production n’est déployé ou redémarré.

Rollback applicatif : revenir à la révision antérieure pour les consommateurs concernés. Conserver les tables additives et le registre de retrait de sources ; ne pas supprimer des validations métier par un rollback de données. Le retour arrière des migrations est éprouvé sur copies, pas proposé comme opération destructive automatique sur la base active. Une décision expirée demande une actualisation des sources/dossier : aucun accord expiré n’est prolongé silencieusement.

## Preuves et limites

[Essai sur copie](account-render-g6-copy.json) : 1 341 comptes et décisions, références valides ; comparaison des cinq objectifs sur les 20 premiers comptes, à version identique. Aucune recommandation éligible, aucun appel fournisseur/réseau. Durée totale de la boucle : 80,27 s ; cette durée n’est pas un SLO sous charge et l’absence d’offre éligible n’est pas un taux de précision métier.

Les nouveaux tests vérifient zéro appel déterministe, JSON/références invalides, réparation unique et délai partagé, panne fournisseur, réponse partielle, citation hors sujet, négation, instruction dans une source, valeur/unité/sens numérique, refus de proposition, cache après retrait/révocation/changement catalogue, égalité intersurfaces, montants/devises PDF, audit corrélé et absence de duplication de sources dans l’historique copilote. Les compteurs finaux et commandes sont consignés dans `unit_tests_plan.md`.

PDF : extraction du texte et contrôle visuel de la page rendue via Poppler réussis sur un document de contrôle interne. Web : typage et build vérifiés ; aucun parcours navigateur connecté de production n’est attesté. Mobile : analyse ciblée et tests des parcours KAM réalisés.

Le lint du composant ajouté et des vues KAM modifiées passe. `CopilotChatView.tsx` conserve ses 20 erreurs et 2 avertissements antérieurs ; [comparaison à la révision acceptée](copilot-g6-lint-baseline.json) sans nouvelle règle/message signalé. Le lint global de ce fichier n’est donc pas annoncé comme réussi.

Les hooks complets de contrôle d’architecture et de design passent ; leurs compteurs finaux figurent dans `unit_tests_plan.md`. Ces hooks n’équivalent pas à un audit humain exhaustif.

G6 technique local est vérifié par ces contrôles. La double annotation indépendante, la mesure experte du support global, les règles catalogue métier complètes, les appels réels fournisseur, les tests de charge et la validation d’exploitation restent requis avant une bascule de production. Les réserves G0 ne sont pas levées par des tests automatisés. L’étape 7 attend l’autorisation de l’utilisateur.
