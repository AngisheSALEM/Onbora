# Étape 10 — évaluation conditionnelle de la conversion

29 décembre 2026. Responsable technique : assistant, selon délégation de l’utilisateur. Révision de départ : `3a48173c7a4aa25c3c1242dcd6bcd1fdb8e68316`. Statut : outillage livré, résultats à valider ; **G10 bloqué par absence d’historique canonique mature**. Aucune autorisation de publier des probabilités.

## Livré

- [Protocole explicite](PROTOCOLE_PREDICTION_G10.md) : cible à 90 jours, population, censure, dates de disponibilité, partitions chronologiques purgées et comptes séparés.
- Module `backend/apps/ai_core/forecasting/` : dataset sourcé G2/G5/G7, variables sans closing, fréquence historique, logistique L2, calibration, Brier/log loss/average precision, intervalles et stabilité par couverture.
- Commande `evaluate_conversion`, réservée à un administrateur actif : audit seul par défaut ; essai et exports privés uniquement sur options explicites. Contrôle d’intégrité et de fraîcheur des candidats, dérive des variables, refus de publication conservé.
- Audit rejouable `scripts/verify_forecasting_g10_copy.py` : copie SQLite cohérente, requêtes en lecture seule, réseau fermé, aucun événement, annotation, entraînement ou backfill créé.
- Résultats techniques de l’étape 9 ajoutés à l’historique avec l’accord reçu. Les résultats de cette étape 10 attendent leur admission explicite.

## Résultat sur les données disponibles

Le [rapport agrégé](forecasting-g10-copy.json) couvre **1 341 comptes**. Il constate **0 événement commercial canonique, 0 revue terrain, 0 proposition et 0 issue exploitable**. Les quatre partitions sont vides. Brier, log loss, PR-AUC, calibration et gains restent inconnus : aucune performance réelle revendiquée et aucun modèle entraîné sur des données métier.

Deux lectures donnent le même dataset ; cinq requêtes pour cette copie vide de journal. Cette mesure ne constitue pas un benchmark de volumes importants. La copie, les octets et l’empreinte logique de la base source, ainsi que le registre indépendant des retraits, sont inchangés. Aucun identifiant de client ou extrait n’est inscrit dans le rapport public.

## Validation et compatibilité

Les tests et contrôles exécutés sont consignés dans `unit_tests_plan.md`. Les 41 nouveaux tests couvrent les calculs connus, scores ex aequo, groupes bootstrap, inconnues, dates tardives, ancrages répétés, frontières temporelles, vrais parcours du journal G7, gains/pertes explicitement reliés, signature, correction, retrait, empreintes, ACL et export privé. Les données de ces tests sont isolées de la base métier.

| Contrôle | Résultat |
|---|---|
| Tests G10 ciblés | 41 réussis, 1,984 s |
| Suite backend complète | 1 664 réussis, 46,971 s |
| Contrats publics et contrôles structurels | G2/Research/G5/G6/G7/G9 vérifiés, douze contrôles structurels réussis |
| Modèles Django | Aucune migration générée, aucune dérive |
| Audits complets | Architecture : 518 fichiers ; design : 375 fichiers, contrôles réussis |
| Données locales | Copie et source inchangées, registre des retraits inchangé |

Web et Flutter n’ont pas été relancés pour ce lot sans changement d’interface ; aucune nouvelle preuve de build ou de parcours mobile n’est revendiquée.

Aucune migration et aucune modification des contrats publics. Aucun changement Web/mobile, déploiement Render, worker, appel fournisseur, acquisition externe ou échange CRM dans ce lot. Transport strict, ACL et neutralisation publique des probabilités conservés.

## Réserves et suite nécessaire

Le code d’évaluation peut être examiné et admis ; le jalon statistique reste non franchi. Les données locales auditées ne prouvent pas le contenu d’un autre environnement. Les seuils du protocole doivent recevoir une validation métier/statistique distincte avant toute conclusion exploitable. Aucune annotation indépendante ni revue réelle n’est remplacée par les tests.

Il reste à recueillir des propositions et issues datées explicitement liées, vérifier la complétude et le mécanisme de censure, attendre les horizons, fixer un nouveau calendrier indépendant, puis exécuter la comparaison et obtenir les validations distinctes. Un essai en observation et une mise en service exigeraient un lot ultérieur ; aucun n’est prétendu terminé. G9 reste également bloqué pour les raisons de son propre rapport.

Retour arrière : ne pas exécuter l’essai hors ligne, conserver les contrats `null`, révoquer les artefacts privés concernés par un retrait et maintenir le runtime déterministe. Aucune donnée canonique n’est à supprimer ni migration à inverser.
