# Étape 2 — dossier commun et preuves, architecture retenue

Le dossier `apps.ai_core.dossier` fournit une persistance de compte, des commandes transactionnelles et des lectures autorisées, sans appel LLM ni collecte réseau. Les routes historiques Web/mobile restent inchangées ; aucune interface ne bascule automatiquement sur ces nouvelles tables.

## Réutilisation et nouvelles entités

| Responsabilité | Persistance retenue | Motif |
|---|---|---|
| Identité canonique | `DossierHead` lié en 1:1 à `Enterprise`, UUID stable et scope serveur | Un homonyme n'est pas une identité ; le rapprochement légal n'est pas inventé. Statut `local_identifier` explicite |
| Source/document/version | `DossierDocument`, versions par compte/clé, empreinte, origine, état de lecture, dates et groupe de source | Les excerpts historiques ne permettent pas de reconstruire un document lu |
| Passage exact | `DossierPassage`, FK document/version, citation et offsets Unicode | Bornes et égalité du texte vérifiées ; page optionnelle fournie par un adaptateur, jamais déduite |
| Observation, besoin, installation | `DossierRecord`, révisions append-only par compte/clé et contrats typés distincts | Sépare statut documentaire, confirmation métier et parc ; permet de préserver les corrections humaines |
| Catalogue/version et alias | `ServiceCatalog` réutilisé ; `DossierOfferVersion` immuable et `DossierOfferAlias` exact normalisé | Le nom libre n'est pas converti automatiquement en service/version |
| Dossier publié | `DossierSnapshot`, version monotone unique par compte, contenu et empreinte | Les profils `CompanyProfileSnapshot` restent conversationnels ; leur FK conversation ne garantit pas une identité de compte |
| Décision | `DossierDecision` lié au snapshot, besoin et version d'offre | `RecommendationRecord` reste conversationnel. Ici seules abstention et revue interne sont permises ; pas de proposition externe |

`SourceObservation`, `Evidence`, `AnalysisSignalObservation`, profils et recommandations historiques restent les originaux de leur parcours. Le dossier est une projection adaptée avec références de migration, et non une seconde source permettant de réécrire ces originaux. Les observations/revues de signaux restent dans KAM ; leur convergence événementielle est prévue aux étapes 3/8. Le backfill reprend le compte, les observations/preuves legacy, le parc admissible et les captures/faits Research présents dans `scraped_data`.

## Invariants

Les commandes résolvent l'accès au compte côté serveur. Le scope d'instance est configuré par `ONBORA_CORE_INSTANCE_ID` ; vide en configuration de production non renseignée, il bloque les écritures. Le client ne choisit jamais son MSP. La lecture vérifie les droits avant assemblage et avant restitution, y compris après réaffectation.

Le document est immuable par version ; ses passages doivent correspondre exactement au contenu capturé, en points de code Unicode et sans normalisation cachée. Un extrait ancien est marqué `legacy_excerpt`, pas `read`. Une source n'est pas indépendante simplement parce qu'elle a un autre domaine : le groupe reste `unestablished` par défaut, et plusieurs reprises d'un communiqué ne promeuvent pas une observation.

Les observations portent valeur, unité, statut, période d'effet, références et éventuel motif d'inconnu. Les champs quantitatifs connus exigent l'unité correspondante. Une inconnue exige `null` et un motif. Les assertions contemporaines de valeurs différentes sont conservées séparément avec leurs références ; aucune moyenne ni écrasement implicite. Les périodes disjointes restent historiques.

Un besoin confirmé exige une revue humaine et un passage de déclaration client contenant son énoncé. Une hypothèse de secteur, un article repris ou une recommandation ne confirme pas un besoin. Le traitement des exigences publiques fiables sera ajouté avec la politique d'éligibilité ; il n'est pas automatiquement autorisé par ce premier contrat.

Une installation `verified` exige une preuve client/CRM revue ; une recommandation ne suffit pas. Un service identifié est toujours accompagné de sa version d'offre. Une installation sans correspondance fiable garde ses IDs nuls et son nom déclaré. Les contrats et montants legacy sont conservés comme déclarés, pas certifiés par leur présence en base.

## Transactions et lectures

Les commandes acceptent `expected_version` et les éditions de record `expected_revision`. Le head est verrouillé et modifié par comparaison de génération ; unicité en base sur compte/version, compte/clé/révision et compte/source/version. Un concurrent périmé reçoit 409 ; il doit relire avant de recalculer. Les erreurs annulent la publication entière. SQLite est testé avec deux connexions concurrentes ; les comportements de PostgreSQL et les charges de production restent à mesurer.

`get_dossier(enterprise_id, version, principal)` valide le schéma, l'empreinte, les références de records, les preuves, le scope, les droits et les expirations. `get_decision(decision_id, principal)` applique le même contrôle au snapshot puis aux liens besoin/offre/contre-preuves. Une décision historique est signalée comme courante ou non et ne porte aucune autorisation d'action externe.

Routes additives sous `/api/ai/` et `/api/v1/ai/` :

- `GET dossiers/<enterprise_id>/` et `GET dossiers/<enterprise_id>/versions/<version>/` ;
- `GET decisions/<uuid>/` ;
- `GET dossiers/<enterprise_id>/comparison/` pour comparer les valeurs CRM à la projection V2 sans écrire ni basculer l'utilisateur.

Les preuves et versions d'offre sont chargées en lot lors des lectures. Les tests vérifient que le nombre de requêtes ne croît pas par observation. Les services de commande sont internes ; aucune API publique de saisie de documents ou décision n'est ajoutée dans ce lot.

## Migration, expiration et restauration

La migration `ai_core.0009` ajoute huit tables sans transformation des originaux. Appliquer le schéma avant de lancer le code, car les contrôles de retrieval consultent les nouveaux garde-fous. Le backfill n'est pas une migration Django automatique.

`backfill_account_dossiers` est en vérification par défaut, exige un administrateur actif et expose `--batch-size` (1–500) et `--after-id`. Chaque compte est une transaction relançable. Les clés historiques déjà adaptées sont conservées, y compris lorsqu'une révision humaine plus récente les corrige. Une modification ultérieure de l'original exige une adaptation/revue explicite, pas un écrasement au rejeu.

Les captures Research restent `candidate` avec leur statut et identité hérités ; une revue legacy reste `legacy_reviewed`, distincte de `supported`. L'absence de document complet ou d'attribution fiable n'est jamais comblée. Les IDs locaux de captures héritées sont cantonnés au compte ; leur reprise/versionnement entre jobs relève de l'ingestion de l'étape 3.

`expire_dossier_sources` propose une vérification puis `--apply`. Le retrait durable écrit d'abord un intent sans texte dans le registre indépendant (`ONBORA_DOSSIER_WITHDRAWAL_LEDGER`), puis efface/neutralise les copies dérivées dans une transaction. Si celle-ci échoue, le registre continue d'en interdire la lecture jusqu'au rejeu. Les snapshots historiques retirés répondent 410. Les anciens documents vectoriels du compte restent fermés jusqu'à une reconstruction depuis les preuves canoniques de l'étape 4, même si leur contenu statique existe encore en archive.

Avant toute réouverture après restauration, conserver le registre courant et exécuter `replay_dossier_withdrawals --actor-id <admin>`. Le rejeu est idempotent. Ne jamais remplacer ce registre par celui de l'archive. Un rollback de schéma après des retraits exige de conserver ces protections ; revenir aveuglément au code antérieur réactiverait potentiellement des copies anciennes. Le rollback testé sur copie ne constitue pas cette autorisation.

Le retrait dérivé ne détruit pas les originaux CRM/visite ni toutes les conversations héritées sans lien fiable au compte. Il ne remplace pas une procédure globale de suppression des données personnelles, incluant fournisseur, sauvegardes et archives. Ces limites sont maintenues dans le cadrage d'exploitation.
