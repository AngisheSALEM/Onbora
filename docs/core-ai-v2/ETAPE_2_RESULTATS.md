# Étape 2 — résultats locaux

Date : 28 décembre 2026. Les résultats P0 précédents ont été inscrits dans `onbora_context.md` avec l'accord explicite de l'utilisateur. L'implémentation de l'étape 2 est livrée localement, sans bascule utilisateur et sans modification des bases actives.

**G0 reste partiellement ouvert** : [décisions et réserves](G0_DECISIONS_ET_RESERVES.md). Les contrats, la politique technique de conservation, le mapping et la liaison locale Analysis sont établis ; le corpus indépendant n'est pas encore annoté et l'exploitation de production n'est pas vérifiée. Aucune précision commerciale ni validation globale de production n'est annoncée.

## Livré

- Dossier de compte canonique, versions de documents, citations exactes et observations typées ; inconnues et contradictions conservées.
- Besoins avec confirmation contrôlée, parc déclaré/vérifié et IDs stables de catalogue/version avec alias exacts.
- Snapshots atomiques versionnés, lectures communes de dossier/décision, vérification des accès et des références inter-entités.
- Comparaison V1/V2 sans bascule, backfill par lots en vérification par défaut et préservation des corrections humaines.
- Expiration/retrait avec invalidation des projections et registre de retraits indépendant ; restauration ancienne et rejeu testés.
- Contrat runtime `dossier.v2.1` et gel vérifiable des frontières de conception ; aucune modification du contrat Research 2.0.

Les modalités et limites sont détaillées dans [l'architecture](ETAPE_2_ARCHITECTURE.md).

## Preuves sur copies

Le [rapport final](recovery-g2-final.json) établit :

| Contrôle | Résultat |
|---|---|
| Nouvelle migration G2 | Application, retour aux migrations initiales puis seconde application réussis ; aucune dérive de modèles |
| Backfill de la copie locale | **1 341 comptes**, **7 052 records**, **1 341 snapshots** |
| Vérification initiale | Aucune écriture de dossier |
| Second passage | Aucun record ou snapshot supplémentaire |
| Lecture et comparaison | Tous les dossiers produits lisibles et comparables |
| Originaux métier | Empreintes des tables Enterprise, SourceObservation, Evidence et parc inchangées |
| Sources des deux dépôts | Octets des bases Onbora/Analysis et registre de suppression Analysis inchangés |
| Analysis restauré | Lecture API V2 authentifiée réussie, accès anonyme refusé, collecte/admission fermées |

Le rapport `recovery-g2.json` conserve l'exercice précédent ; le rapport `recovery-g2-final.json` ajoute le contrôle d'API authentifiée. Les exercices n'utilisent aucun serveur distant et ne lancent aucun worker. Les copies, logs bruts et corpus de revue restent privés sous `backend/tmp`, ignorés par Git.

Le corpus de 180 cas est constitué depuis les 431 jobs publics terminés, avec 138 cas de développement et 42 de test. Les deux annotations et l'arbitrage restent vides : [manifest de préparation](review-manifest.json). Cette préparation lève le manque de corpus matériel, pas la réserve d'annotation indépendante.

## Vérification logicielle

La suite `apps.ai_core.test_dossier` couvre les homonymes, passages Unicode exacts, preuve d'un autre compte, quantités/unités, besoin confirmé sans source, reprises de médias, contradictions et périodes, conflits de version, rollback transactionnel, concurrence réelle sur deux connexions, catalogue/version/alias, backfill relancé et correction humaine, expiration/retrait, réaffectation pendant lecture et restauration sans résurrection.

Le dossier est une couche backend additive. Les routes et rendus historiques Web/mobile sont conservés ; aucune nouvelle revue visuelle ni bascule de ces consommateurs n'est revendiquée. L'ingestion en fonctionnement, le retrieval canonique et la convergence des rendus restent aux étapes 3, 4 et 6.

Validation finale : **1 456 tests backend réussis en 30,638 s**, dont **35 nouveaux tests dossier**. Audit architecture sur 449 fichiers Python et audit design sur 365 fichiers réussis ; aucune dérive de modèles (`makemigrations --check --dry-run`). Les 12 contrôles structurels de contrats et la comparaison du schéma généré passent également. Le détail est consigné dans `unit_tests_plan.md`.

Le gel des schémas se vérifie avec `scripts/verify_core_ai_contracts.py` et l'absence de dérive du schéma runtime avec `scripts/export_dossier_contract.py --check`. Les tests hors ligne utilisent une base et un chemin de registre distincts de l'application ; aucun fournisseur externe n'est appelé.

Les résultats nouveaux de ce lot attendent une admission explicite dans l'historique. L'étape 3 n'a pas été commencée.
