# Préparation longitudinale G10 et suivi G9

29 décembre 2026. Base : `684f83925133c1d8b99c105fc9e8a5695744da66`. Résultats précédents admis dans l’historique avec l’accord reçu. Ce lot prépare le nouveau dispositif ; il ne déclare ni G9 ni G10 franchi.

## Livré

- [Politique et procédure concrètes](DISPOSITIF_LONGITUDINAL_G10.md), conservation structurée proposée de 540 jours, textes toujours limités à 90 jours, quatre fenêtres de 120 jours et horizon de 90 jours. Deux activations distinctes, aucune exécutée : approbation administrateur puis flag de collecte.
- Trois tables, capture atomique prospective dans la validation terrain G7, variables immuables sans texte ni closing, issues datées explicitement liées et journal compensatoire respecté. Aucune reconstitution de dates passées.
- Dataset d’évaluation longitudinal, contrôles de l’approbation/calendrier, empreintes des métadonnées, ACL, censure et sélection, nouvelle source optionnelle de la commande d’évaluation. Aucun endpoint public de prédiction.
- Expiration des textes distinguée du retrait explicite, suppression des observations et issues, contrôle du registre hors sauvegarde, purge bornée par la politique. Les anciennes entrées restent des retraits explicites. Les exports individuels sont désactivés pour ce chemin.
- Quatre contrats exécutables exportés et script de vérification ; migration 0018 vérifiée sur copie avec application/inversion/seconde application, sans changement des tables métier historiques.

## Preuves et limites

La [copie contrôlée](longitudinal-g10-copy.json) couvre 1 341 comptes. Trois tables vides après migration, aucune approbation, observation ou issue créée ; collecte désactivée, aucun apprentissage ou réseau. Sources et registre inchangés pendant cet exercice. Le schéma seul ne rend pas les données matures.

La [migration locale](local-longitudinal-g10-verification.json) est ensuite appliquée après sauvegarde privée vérifiée. Les tables métier sont conservées, aucune migration ne reste en attente, aucune approbation ou observation n’est insérée et le flag reste désactivé. Un premier contrôle d’empreintes mélangeait les représentations de lecteurs SQLite/Django ; le rapprochement avec le même lecteur SQLite confirme la conservation de toutes les données métier. Le registre est identique à la copie antérieure à la migration.

**Validation finale : 1 711 tests backend réussis en 49,788 s**, dont 32 nouveaux tests longitudinaux. Quatre nouveaux contrats et les contrats G2/Research sont vérifiés, ainsi que douze contrôles structurels. Audits réussis : 528 fichiers Python backend et 375 fichiers UI ; aucune dérive de modèles. Aucun nouveau build Web ou test Flutter n’est revendiqué pour ce lot backend.

Les tests d’intégration utilisent une horloge contrôlée et les vrais services G7 : la durée du document n’est pas artificiellement allongée. Une issue explicitement perdue reste lisible comme attestation après effacement normal du texte ; un retrait explicite efface l’observation et l’issue, y compris après une restauration de lignes. Cela démontre le chemin technique, sans établir de précision prédictive sur le portefeuille.

La politique de 540 jours reste une proposition à approuver. Aucun modèle numérique n’est activé ; les probabilités restent `null`. Une validation statistique exige toujours des observations réellement collectées sous cette politique, des issues matures, les mesures du protocole et des validations distinctes. L’ancien protocole V1 conserve son refus ; aucun raccourcissement de l’horizon ni déplacement rétrospectif des fenêtres n’est effectué.

## G9

Le plugin Render renvoie encore `USER_NOT_LOGGED_IN` pendant ce lot, y compris au dernier contrôle à 16:10 UTC. Aucune inspection d’espace/service, création de ressource ou déploiement n’est attestée. La documentation d’accès a été consultée ; aucune nouvelle intégration ni clé n’est demandée pour contourner la connexion existante.

Le [nouveau contrôle de corpus](review-readiness-g9-longitudinal.json) confirme l’empreinte des 180 cas : 0 annotation A, 0 annotation B, 0 arbitrage. Les grilles privées précédemment préparées restent disponibles ; aucun relecteur ou avis KAM n’est inventé. Connexion Render, revue indépendante de la release, pilote KAM et mesures d’exploitation réelles restent ouverts.

## Retour arrière

Conserver le flag de collecte à `False` arrête toute nouvelle capture, sans réintroduire de probabilité. Les données déjà approuvées, lorsqu’il y en aura, conserveront leur échéance et les contrôles de retrait ; la purge reste une opération distincte. Aucun worker ou appel externe n’est lancé. Une inversion de 0018 n’est éprouvée que sur copie et ne doit pas être utilisée sur une collecte active sans plan de conservation/reprise.
