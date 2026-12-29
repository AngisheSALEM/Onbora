# Mise en service Render — Core AI V2

Cette procédure prépare la cible choisie par l’utilisateur. Elle ne constate aucun déploiement distant. Le modèle de production est [render-production.yaml](../../deploy/render-production.yaml) ; le fichier racine historique reste une configuration de prévisualisation, impropre à une mise en production telle quelle.

## Ressources à examiner avant application

Le modèle propose deux services Web `starter` et un disque de 1 Go. Ce sont des ressources payantes à examiner dans le plan Render avant approbation ; aucune n’a été créée par cet exercice. Il ne crée pas de PostgreSQL : `DATABASE_URL` doit viser la base durable retenue et vérifiée, jamais une SQLite éphémère ni une base supposée être la production à partir de son seul nom.

Les disques sont attachés à un service payant et ne sont pas accessibles pendant le pré-déploiement. Le backend et son éventuel worker supervisé partagent donc le même service et le même disque ; ne pas ajouter un worker indépendant supposé partager ce volume. Les contraintes de disponibilité et de dimensionnement d’un service avec disque sont à valider sur la cible. Sources : [disques Render](https://render.com/docs/disks), [déploiements](https://render.com/docs/deploys).

Le modèle démarre avec `ONBORA_CORE_BOOTSTRAP_ONLY=True`, V2 désactivée et worker désactivé. Le bootstrap ne charge pas Django et ne lit aucune base : `/api/` renvoie uniquement `configuration_required`, les autres chemins renvoient 503. Il ne sert pas les fichiers du disque. Ce statut permet la préparation du service sans exposer l’application ; il ne constitue ni une disponibilité métier ni un pilote réussi.

## Ordre des opérations

1. Connecter Render, sélectionner le bon espace et inventorier ses services, déploiements actifs, régions, volumes et bases. Identifier la version réellement servie et l’origine des données. Examiner le plan du modèle de production avant toute création ou modification. Désactiver aussi l’Auto Sync du Blueprint dans Render : `autoDeployTrigger: off` contrôle les déploiements de code, pas tous les effets d’une synchronisation de Blueprint. [Référence Render](https://render.com/docs/infrastructure-as-code).
2. Identifier le PostgreSQL et les fichiers réellement utilisés par l’ancien hébergement. Obtenir une sauvegarde cohérente, la restaurer sur une cible isolée, vérifier volumes, relations, références et suppressions. Prévoir la fenêtre de gel ou de synchronisation finale des écritures avant de déplacer le trafic. Ne jamais arrêter ou supprimer l’ancien hébergement sur la seule base d’un test local.
3. Fournir les secrets dans les paramètres Render, sans les publier dans Git ou dans une conversation. Conserver l’identifiant MSP de l’instance pendant ce déplacement. Configurer les domaines exacts, les origines Web/CSRF, `DATABASE_URL`, le transport strict et l’URL/authentification du fournisseur de recherche. La construction frontend refuse une origine API absente, non HTTPS ou locale.
4. En bootstrap, préparer les données via l’accès opérateur du service : appliquer les migrations sur la base cible après sauvegarde vérifiée, transférer les médias sous `/var/data/media` et **le dernier registre de retrait indépendant** sous `/var/data/privacy/dossier-withdrawals.jsonl`. Le registre ne doit jamais provenir d’une archive plus ancienne qui annulerait des suppressions. Vérifier son empreinte, son périmètre et sa reprise. Ne jamais créer un registre vide pour contourner un registre manquant. Vérifier également les routes et autorisations de téléchargement des médias sur la cible.
5. Désactiver le bootstrap uniquement lorsque ces données sont prêtes. `start_services.py` exécute alors `check_core_runtime` avant de lancer HTTP. Le contrôle vérifie migrations, configuration de sécurité, version/instance, PostgreSQL, transport strict, montage du registre et emplacement des médias. Il ne remplace pas une restauration ni un essai connecté. Tout échec empêche le démarrage métier. Aucun `seed_all` n’est exécuté, aucune migration n’est exécutée pendant la construction.
6. Matérialiser V2 par lots, en parallèle de V1 et sans écraser les corrections humaines. Vérifier les lots et leur rejeu. Reconstruire les index canoniques avec la même identité autorisée ; les index précédents restent disponibles, mais leurs sources et permissions restent revalidées à chaque lecture.

```text
python manage.py backfill_account_dossiers --actor-id <admin> --batch-size 100
python manage.py backfill_account_dossiers --actor-id <admin> --batch-size 100 --apply
```

Reprendre avec `--after-id` selon le résultat du lot ; ne pas traiter le premier lot comme tout le portefeuille. L’exercice reproductible complet est `scripts/verify_rollout_g9_copy.py`, qui ne travaille que sur une nouvelle copie locale.

7. Inspecter la génération du déploiement, passer en comparaison sans effet, puis classer les divergences. La version doit être celle réellement déployée (`RENDER_GIT_COMMIT`), pas seulement le dernier commit du dépôt.

```text
python manage.py core_rollout
python manage.py core_rollout --mode shadow --user-id <admin> --generation <g> --release-id <sha>
python manage.py compare_core_shadow --user-id <admin>
```

8. Réunir les preuves réelles sous le [contrat G9](release.g9.v1.schema.json). L’artefact lie version, instance, environnement, cohorte et dates ; les références doivent identifier les vraies revues et mesures. Les fixtures de tests, une décision de l’assistant ou les métriques sur copie ne constituent pas une double annotation indépendante. Les preuves restent valides au plus sept jours. Le seuil de précision/support est 95 %, les assertions critiques non soutenues ou fuites sont bloquantes ; précision, rappel et intervalles de Wilson à 95 % sont calculés. Les SLO sont vérifiés sur au moins trente mesures de chaque parcours ; ils restent à éprouver sous charge représentative.
9. Déployer le code approuvé, vérifier sa version effective, activer le flag global, puis ouvrir uniquement la cohorte relue. Les ACL existantes restent obligatoires. L’acquisition et l’échange sont des autorisations séparées, absentes par défaut ; vérifier leur destination/authentification et leurs budgets avant de les demander.

```text
python manage.py core_rollout --mode pilot --user-id <admin> --generation <g> --release-id <sha> --cohort <id1> <id2> --evidence <preuve.json>
```

Le pilote de lecture n’autorise aucun échange CRM ni aucune collecte. Pour activer explicitement ces effets, les options sont `--acquisition` et `--exchange`, sous les mêmes preuves. Le worker reste un choix distinct (`ONBORA_CORE_WORKER_ENABLED=True`, opérateur explicite `ONBORA_CORE_WORKER_USER_ID`) ; chaque tentative relit les autorisations du déploiement. Un effet déjà émis vers un fournisseur peut terminer son reçu ; l’arrêt interdit les nouveaux départs, il n’annule pas une opération distante déjà reçue.

10. Observer au moins 24 h de pilote, recueillir les avis KAM dans l’écran de suivi et examiner corrections/rejets, utilité et préparation. Le passage général exige une revue KAM active distincte de l’opérateur, une nouvelle preuve pour le périmètre général et la version courante. Cette durée est la politique initiale de l’outillage, pas une disponibilité déjà démontrée.

```text
python manage.py check_core_runtime --metrics
python manage.py core_rollout --mode general --user-id <admin> --generation <g> --release-id <sha> --evidence <preuve-generale.json>
```

Les métriques agrègent les surfaces de la version sur 24 h, toutes générations de cette fenêtre ; la génération retournée est l’état actuel. Les avis KAM sont ceux de la génération courante. Le p95 interne mesure le traitement applicatif, pas le trajet réseau ; mesurer aussi le HTTP complet et les appels fournisseur. Une absence de mesure reste inconnue. Les codes 503 d’un arrêt volontaire sont enregistrés et peuvent déclencher l’alerte d’indisponibilité ; les distinguer d’un incident involontaire pendant l’exploitation.

## Retour arrière sans suppression

```text
python manage.py core_rollout --mode off --user-id <admin> --generation <g>
```

`off` est autorisé même avec une preuve expirée. Il ferme les surfaces V2 contrôlées et empêche les nouveaux claims de recherche/échange ; les jobs non traités restent disponibles. Le flag d’environnement peut aussi être désactivé et le worker arrêté. Aucun snapshot, index, événement ou dossier n’est supprimé. Ne pas inverser 0017 sur les données actives : cette inversion n’a été éprouvée que sur copie.

Les adaptateurs V1 restent conservés pendant la transition ; un rollback n’autorise pas le retour à une valeur inventée ou une source retirée. Servir seulement un dernier dossier/rendu déterministe encore autorisé, ou un état indisponible. Ne pas restaurer un vieux registre de retrait avec une sauvegarde de base. Le retrait définitif des chemins V1 relève d’un lot distinct après stabilité et réconciliation.
