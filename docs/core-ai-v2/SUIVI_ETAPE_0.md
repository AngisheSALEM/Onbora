# Core AI V2 — suivi de l'étape 0 au 28 décembre 2026

Statut : étape 0 poursuivie, G0 non franchi. Les [constats initiaux](ETAPE_0_INVENTAIRE.md) ont été admis dans `onbora_context.md` avec l'accord explicite de l'utilisateur. Ce suivi décrit les résultats nouveaux et leurs limites.

## 1. Arbitrages confirmés

L'utilisateur a retenu **un seul MSP par instance**, après demande de recommandation et confirmation. Une instance accueille tous les utilisateurs et comptes clients du MSP. Le code est commun et les déploiements standardisés ; données, secrets, fichiers, caches, index et workers sont isolés par instance. `scope_id` est un contexte d'installation stable résolu côté serveur, jamais un sélecteur client. Cette décision remplace la réponse multi-MSP provisoire.

L'assistant est désigné pour préparer et valider les choix techniques, les critères métier et l'exploitation. Les validations portent sur des preuves disponibles ; aucune double annotation indépendante ou vérification de production n'est prétendue.

La [matrice d'accès](CONTRATS_ET_ACCES.md) et les descriptions des contrats préparatoires reflètent ce choix. Leurs invariants d'accès n'ont pas encore été raccordés au runtime. Les contrats Research V2 existants et les routes restent compatibles.

## 2. Défaut de duplication radar : cause et correction

Le test initial était dépendant de l'heure : il pouvait passer après le changement de jour UTC. La reproduction à heure figée montre la cause : `timezone.now().date()` utilisait le jour UTC, alors que le lookup Django `calculated_at__date` utilisait le fuseau actif. À 23 h 30 UTC en hiver à Paris, l'écriture tombe le lendemain local mais la recherche porte sur la veille ; le rejeu recrée les snapshots. La soustraction historique en UTC décalait aussi certains jours locaux autour des changements d'heure.

Correction limitée à deux points :

- `seed_kam_portfolios` calcule ses dates et son historique à partir de `timezone.localtime()`, afin de préserver les jours du calendrier local et les offsets historiques.
- `ChurnRadarService.refresh_account_assessment` détermine le jour avec `timezone.localdate(snapshot_at)` et utilise le même instant capturé pour l'insertion. Une seule lecture de l'horloge évite un décalage entre recherche et écriture autour de minuit.

Trois tests supplémentaires couvrent :

1. Conservation des IDs et dates après rejeu du seed : fuseaux Europe/Paris et America/New_York, frontière UTC/local, passage heure d'été et retour heure d'hiver.
2. Réutilisation du snapshot dans un même jour local.
3. Création d'un nouveau snapshot au changement de jour local, même si la date UTC est identique.

Avant correction, ces tests échouent avec six échecs en comptant les sous-cas. Après correction : **22 tests ciblés réussis**, puis **1 394 tests backend réussis en 31,045 s** sur la suite complète, avec le profil hors ligne et une base de test dédiée. Le test d'idempotence existant est conservé. Les traces fournisseur non configuré attendues dans certains tests ne sont pas des erreurs de suite.

Le contrôle en lecture seule de la base locale trouve **465 snapshots pour 465 couples compte/jour** dans le fuseau configuré Europe/Paris : aucune suppression de données n'est nécessaire. Les six offres actives sans marqueur d'exclusion portent toutes `provider=CONCURRENT` ; elles ne constituent pas un historique de ventes Orange. Leur vérification contractuelle reste non établie. Agrégats : [radar-local-check.json](radar-local-check.json).

Ce correctif rétablit l'idempotence séquentielle et le calendrier ; il n'ajoute pas de contrainte d'unicité transactionnelle pour des écritures concurrentes. Ce point reste à traiter avec les invariants de persistance du dossier et du radar V2. Aucune migration de schéma ou réparation de la base applicative n'a été exécutée.

## 3. Sauvegarde, restauration et graphe de migrations

L'exercice reproductible est fourni par `scripts/verify_core_ai_v2_recovery.py`. Il crée uniquement des fichiers neufs sous `backend/tmp/g0-recovery-<id>/`, ignorés par Git. Aucune base, archive, clé ou donnée brute n'est publiée. Les bases sources sont ouvertes en lecture seule, copiées via l'API SQLite backup et vérifiées par intégrité et clés étrangères. Aucun serveur ou worker n'est lancé ; les connexions non-loopback sont bloquées, y compris dans les sous-processus de restauration.

Résultats vérifiés sur les copies :

| Contrôle | Résultat |
|---|---|
| Onbora : sauvegarde puis restauration dans un autre fichier neuf | Réussite ; nombres de lignes de toutes les tables conservés |
| Onbora : historique/graphe Django | Cohérent ; aucune migration en attente |
| Onbora : `migrate`, `check`, `makemigrations --check --dry-run` | Réussite ; aucune dérive de modèle détectée |
| Analysis : historique/graphe Django | Cohérent ; aucune migration en attente |
| Analysis : commandes applicatives de sauvegarde/restauration | Réussite sur copies |
| Analysis : suppression postérieure à la sauvegarde | Suppression effectuée uniquement sur la copie de travail et son registre privé ; non ressuscitée lors de la restauration |
| Analysis : rejeu supplémentaire des suppressions | Idempotent ; nombre de jobs inchangé au second rejeu |
| Analysis restauré : admission et collecte | Fermées, service maintenu en pause |
| Marqueur de restauration en cours | Retiré après succès des contrôles |
| Fichiers sources et registre de suppression original | Inchangés |

Rapport horodaté : [recovery-local.json](recovery-local.json). Cet exercice ne valide pas une restauration cloud, la performance sous charge ni un environnement de production. Les sauvegardes de copies et le registre de suppression sont distincts ; la restauration n'utilise jamais un registre ancien contenu dans l'archive pour remplacer le registre courant.

Le `.venv` du dépôt Analysis pointe vers un interpréteur absent sur cette machine. L'exercice utilise donc l'environnement Python Onbora fonctionnel, sans modifier le dépôt Analysis. Le rapport indique le runtime utilisé ; la reproductibilité avec l'environnement de déploiement Analysis reste à confirmer.

Reproduction depuis la racine Onbora, avec une sortie neuve :

```powershell
backend/venv/Scripts/python.exe scripts/verify_core_ai_v2_recovery.py --analysis-root "C:/Users/Salem/Documents/projet/onbora analysis api" --analysis-db "C:/Users/Salem/Documents/projet/onbora analysis api/private/collaborator-live.sqlite3" --output "backend/tmp/g0-recovery-verification.json"
```

Si un registre de suppression externe est configuré, fournir son chemin réel avec `--analysis-ledger`. En son absence, l'exercice refuse de continuer si la copie contient déjà des reçus de suppression. Conserver les copies privées selon la politique de conservation ; le script ne supprime et n'écrase aucun fichier préexistant.

## 4. Prochaines preuves pour G0

| Travail | Avancement |
|---|---|
| G0-B01 — duplication des snapshots | Résolu dans le périmètre calendrier, tests complets réussis |
| G0-02 — graphe des migrations sur copie | Réalisé pour les deux dépôts locaux |
| G0-03 — origine des six offres | Fournisseur concurrent identifié ; preuve contractuelle toujours inconnue, exclusion des ventes MSP requise |
| G0-05 — périmètre MSP | Mono-MSP par instance confirmé ; correspondance effective des identités Analysis et politique de conservation à finaliser |
| G0-06 — responsabilité | Assistant désigné pour technique/métier/exploitation ; aucune revue indépendante inventée |
| G0-08 — exercice de restauration local | Réalisé ; stockage et reprise de production à confirmer |
| G0-04 — contrats | Draft à 15 définitions, cadrage d'installation précisé ; revue exhaustive des validations inter-entités et gel restant à réaliser |
| G0-07 — benchmark métier | 24 cas de contrat préparés ; corpus indépendant de 150–300 décisions doublement annotées non constitué |
| G0-09 — exploitation cible | Lanceur effectif, versions déployées, coûts/quotas et fournisseur à confirmer ; environnement Analysis local à reconstruire ou valider séparément |

Les 1 394 tests et la restauration locale ne suffisent pas à valider ces derniers points. L'étape 1 ne démarre pas sur la base d'un G0 déclaré complet par anticipation.

## 5. Complément du 28 décembre — entrée limitée dans les corrections P0

L'utilisateur a ensuite demandé explicitement de poursuivre l'étape 0 puis de réaliser l'étape 1. La décision [CADRAGE_P0](CADRAGE_P0.md) précise les contrats effectivement vérifiables et les limites d'exécution. Les corrections de confiance et d'accès ont été réalisées dans le dépôt et sur bases de test/copies isolées, sans déclarer G0 globalement franchi. Le corpus indépendant, la conservation et la configuration d'exploitation restent ouverts ; ils ne peuvent être remplacés par les tests logiciels.

Preuves supplémentaires : sept migrations nouvelles passent l'application, le retour aux migrations d'origine et une seconde application. Les comptages applicatifs sont préservés, les deux fichiers sources et le registre Analysis restent inchangés. [Rapport sur copies](recovery-p0.json). Le contrat Research V2 et le dépôt Analysis ne sont pas modifiés. Les services locaux testés sur les ports 8000/8001 ne répondent pas : l'intégration avec un serveur Analysis actif reste explicitement bloquée.

Le [bilan de l'étape 1](ETAPE_1_RESULTATS.md) distingue la livraison des correctifs P0 et la validation d'une V2 exploitable. Aucune étape 2 ni bascule de production n'est effectuée dans ce lot.

## 6. Complément après admission de l'étape 1

La demande suivante de l'utilisateur autorise le traitement des réserves puis l'étape 2. Les [décisions G0](G0_DECISIONS_ET_RESERVES.md) remplacent le tableau de travaux restant pour le suivi courant : contrats figés, conservation technique et mapping arrêtés, identité locale Analysis contrôlée, lecture authentifiée de l'API restaurée vérifiée, corpus privé de 180 cas préparé. Double annotation indépendante et exploitation réelle restent ouvertes. L'étape 2 est livrée dans le périmètre local/additif, sans déclarer G0 globalement franchi ; [bilan](ETAPE_2_RESULTATS.md).
