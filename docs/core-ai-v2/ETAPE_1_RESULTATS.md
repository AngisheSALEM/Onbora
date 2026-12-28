# Étape 1 — résultats des corrections P0

Date : 28 décembre 2026. Statut : implémentation et validation locales terminées ; G1 satisfait sur la suite exécutée. G0 garde les réserves décrites dans [CADRAGE_P0](CADRAGE_P0.md). Aucune mise en production, migration de base active ou étape 2 effectuée.

## Résultats fonctionnels

| Défaut | Résultat |
|---|---|
| Admission dispersée | Politique commune utilisée par les lectures AI/KAM, contexte, parc, radar, comparatifs, exports et production de documents d'index. Les données historiques restent stockées. |
| Budgets et revenus inventés | Suppression des replis 2 500 et pourcentages de CA ; montants prévisionnels inconnus conservés à `null`, y compris anciens caches et prévisions post-visite. |
| Probabilité sans calibration | Neutralisée au backend, modèles de sortie, caches et interfaces. Les scores de priorité deviennent déterministes et peuvent rester inconnus. |
| Santé positive par défaut | Plus de durée d'inactivité imposée, bonus automatique de rendez-vous ou compte vide réputé sain. `UNKNOWN`, scores nuls et aucun snapshot numérique pour un compte sans faits. |
| Signaux trop affirmatifs | Catégorie initiale inconnue ; pas de promotion LLM, sectorielle ou financière. Anciennes classifications archivées puis neutralisées par migration réversible. |
| Replis de briefing | Retrait des contrats, interlocuteurs, installations, opportunités et parts de portefeuille fabriqués. Les données saisies et le parc admissible restent consultables. |
| Analytics sans historique | Page sectorielle raccordée à l'API autorisée ; états chargement/erreur/vide/données insuffisantes. Les anciennes courbes sans source ne sont plus utilisées par cette page. |
| Accès | Vérification du compte avant export, comparaison et recherche ; revalidation du propriétaire lors de l'application d'un job. Outils CRM fermés sans principal et en cas d'homonymie. Comparatifs automatiques limités au périmètre autorisé. |
| Transcription | Authentification, permission KAM spécifique pour son parcours, limite de fichier et quota applicatif partagé. Erreurs fournisseur rendues sans détails internes. |
| Traces | `AIRun`, corrélation HTTP/worker, statuts dégradés, codes d'erreur et latence ; diagnostics d'admission par job sans texte brut. |
| Journal métier | `CommercialEvent` minimal : validation humaine transactionnelle et idempotente liée à une version de session. |

La recherche publique du catalogue et la santé technique minimale restent publiques ; elles ne livrent aucun compte. L'inventaire d'outils devient authentifié. Le filtre d'admission exclut les marqueurs explicitement identifiés ; il ne certifie pas les lignes sans marqueur.

Le comparatif conserve sa base déterministe de taille/secteur. L'ancienne contribution lexicale hybride est désactivée : des vecteurs non versionnés pouvaient modifier le choix des pairs. Sa réactivation relève de l'évaluation de l'étape 4.

## Contrôles exécutés

| Contrôle | Résultat observé |
|---|---|
| Backend complet, profil hors ligne, base de test dédiée | **1 421 tests réussis**, 27,443 s ; aucun problème Django |
| Nouvelle suite `apps.ai_core.test_p0_trust` | **27 tests réussis** ; inconnues, anciens caches, ACL, révocation, homonymes, traces, journal, migrations de signaux |
| Performance des lectures portefeuille | Test de nombre constant de requêtes maintenu ; 10 requêtes pour les comptes de la fixture |
| TypeScript | `npx tsc --noEmit` réussi |
| ESLint | Huit fichiers Web touchés, aucun avertissement/erreur |
| Build Next.js | `npm run build` réussi |
| Flutter KAM | **18 tests réussis**, incluant deux tests de contrat `null`, parcours et mises en page |
| Design | Audit complet : 365 fichiers conformes aux règles automatisées |
| Architecture | Audit complet : 435 fichiers Python sans anomalie détectée |
| Diff | `git diff --check` réussi |
| Migrations/restauration | Sept migrations appliquées sur copie, retour aux migrations d'origine puis seconde application réussis ; vérification de dérive des modèles réussie |
| Sources | Bases Onbora/Analysis et registre de suppression original inchangés |

Les attentes historiques qui validaient des données fabriquées ou un accès à un pair hors portefeuille ont été remplacées par les invariants P0. Les tests d'isolation, d'idempotence et de performance sont conservés. Aucun fournisseur LLM externe n'a été appelé par la suite backend. Les tests et builds ne constituent pas une revue visuelle manuelle dans le navigateur.

Rapport de migration/restauration publiable, sans données brutes : [recovery-p0.json](recovery-p0.json). Les logs locaux et copies privées restent sous `backend/tmp`, exclus de Git.

## Migration et retour arrière

Les migrations `sales.0027–0028` changent les valeurs par défaut sans réécrire les données existantes. `kam.0028–0029` introduisent les valeurs inconnues/nulles. `ai_core.0007–0008` créent les deux journaux et ajoutent les diagnostics. `kam.0030` archive la classification précédente de chaque actualité non versionnée, neutralise ses chiffres et se rejoue sans écraser l'archive. Le retour ne restaure que les lignes neutralisées restées intactes ; les résultats réanalysés par la nouvelle politique sont préservés.

Le script `scripts/verify_core_ai_v2_recovery.py` vérifie les graphes par application et utilise seulement des fichiers neufs privés. Le rollback du schéma est une preuve de réversibilité sur copie. En exploitation, ne pas réactiver un ancien code qui réintroduit une fuite ou un montant inventé : désactiver le parcours concerné tout en conservant les protections P0, restaurer sur un emplacement isolé et rejouer les suppressions courantes avant toute réouverture. Ne pas rejouer mécaniquement la migration inverse de classification sur un service ouvert.

Les nouvelles valeurs par défaut ne permettent pas d'identifier les anciennes valeurs arbitraires dans les champs CRM non marqués. Leur provenance reste à contrôler ; aucune réécriture massive n'est faite sans preuve. Les anciens documents d'index et faits non versionnés doivent être repris avec le dossier canonique et la suppression propagée des étapes 2–4.

## Limites et suite

Pas de précision commerciale mesurée, de benchmark indépendant complet, d'intégration fournisseur/Analysis active ou de restauration de production vérifiée. Les durées de conservation, le gel exhaustif des contrats dossier/preuves et l'identité Analysis de déploiement restent ouverts en G0.

L'empreinte de dossier est une révision de contenu préparatoire, pas encore un snapshot canonique monotone. Le journal est minimal : coûts/tokens, versions de prompts/catalogue et événements CRM exhaustifs restent aux étapes prévues. Les règles P0 sont prudentes mais non calibrées statistiquement. Les recommandations/contrats unifiés, l'éligibilité catalogue et la preuve exacte sont aux étapes 2–6.

L'idempotence calendrier des snapshots est corrigée ; la contrainte de concurrence en base reste à traiter. Le quota DRF est une protection applicative, pas une limite distribuée de passerelle. Aucune certification globale de sécurité ou de conformité n'est déduite des audits automatisés.

Les résultats de ce lot sont documentés ici et attendent l'admission explicite dans `onbora_context.md`, conformément à la règle 3 de `agent.md`. L'historique contient déjà les résultats antérieurs autorisés et la demande de réaliser ce lot.
