# Étape 8 — veille, radar, comparatif et analytics

Livraison locale du 28 décembre 2026, révision de départ `deba770`. Responsable technique/métier/exploitation : assistant, conformément à la délégation de l’utilisateur. L’étape 7 est admise dans `onbora_context.md` par l’accord explicite de passage à l’étape 8. Les résultats ci-dessous attendent leur admission ; l’étape 9 n’est pas engagée.

## Parcours et sources

Le module `intelligence_sources` lit les dossiers G2 en groupe, revalide les documents, extraits, retraits, expirations, contradictions et assertions G6, puis rapproche le journal canonique. Les droits sont vérifiés avant et après assemblage. Un événement compensé est exclu même si la correction est hors de la fenêtre analysée. Une date inconnue reste inconnue ; la date d’ingestion ne remplace jamais la date de survenue. Les clics catalogue du KAM ne sont pas des propositions reçues, refus, gains ou adoptions du client.

Les routes explicites `/api/kam/intelligence/` exposent `portfolio/`, `radar/<id>/`, `comparison/`, `sector/` et `watch/`. Elles utilisent le périmètre autorisé de l’instance MSP. L’écran Web `/kam/intelligence` permet de relire radar, veille, comparatif et indicateurs ; il reste hors de la navigation principale avant la bascule de l’étape 9. Les écrans V1 et leurs contrats restent disponibles pendant cette transition, sans être présentés comme des projections G8. La route historique de rafraîchissement de veille délègue déjà au nouvel ordonnanceur.

## Radar commun

`canonical_radar` porte la politique `radar.g8.v1`. Les trois anciens moteurs disposent d’adaptateurs de compte vers ce même service. Une lecture GET ne crée ni évaluation ni snapshot. Le POST explicite persiste une projection sous contrainte d’unicité `(compte, empreinte)` ; l’empreinte couvre dossier, journal admissible, politique et jour de calcul. Un nouveau jour ou un nouvel événement constitue une nouvelle version de calcul, même sans modification du dossier.

Les événements d’incident conservent l’identifiant racine littéralement cité, l’état ouvert/résolu et la criticité explicitement relue. Plusieurs sources portant la même racine ne comptent qu’un incident ; le dernier état daté s’applique. Un incident critique impose sa résolution avant une proposition et ne produit aucune opportunité d’upsell. Les éditeurs Web et Flutter permettent cette revue explicite. Les extraits sans identifiant ne suffisent pas à fabriquer une racine.

L’absence d’historique ne devient plus « 999 jours sans contact », y compris dans l’ancien évaluateur. Une inactivité exige une interaction canonique datée. Les échéances déjà dépassées restent visibles. Aucun pourcentage de santé ou de churn calibré n’étant établi, les projections G8 exposent les risques observés, la couverture, les sources et l’action, avec scores à `null` ; elles ne déclarent pas un compte sain par défaut.

## Veille durable et notifications

`AccountWatch` conserve propriétaire, job, dernière tentative effective du worker, dernier succès, prochaine échéance, budget, raison du retard, échecs et état. Tous les comptes du portefeuille ayant un KAM sont inscrits ; aucun plafond global de trois comptes n’existe. La limite de trois jobs actifs par propriétaire et le lot de travail du tick protègent la charge. Les comptes dus sont servis par ancienneté d’échéance puis identifiant ; les succès repartent à J+1, laissant passer les autres comptes. Les propriétaires saturés sont traités en groupe, sans verrouiller chaque compte.

Le budget initial est de trois jobs par jour et par compte. Les échecs déclenchent un délai exponentiel `300 × 2^échecs` secondes, plafonné à 24 h, un circuit ouvert après trois échecs et une file d’échec après cinq. Une identité invalide ou un propriétaire inactif ferme également le compte. L’API de reprise exige un administrateur, refuse un job en cours et conserve le budget journalier. Les réaffectations actualisent le propriétaire ; les workers de recherche recontrôlent leur accès.

Le succès terminal, ses compteurs et `WatchNotification` sont enregistrés atomiquement avec l’ingestion. La notification n’est délivrée qu’après commit, avec unicité par job et relecture de la version source. Un rollback ne publie rien ; une reprise ne duplique pas la notification. Une version retirée/expirée ou un accès révoqué ferme la notification. Les notifications en attente peuvent être reprises par la commande. Un job terminal abandonné avant son callback est réconcilié au tick suivant.

Les métriques distinguent comptes éligibles, inscrits/non inscrits, dus, retard de plus d’un jour, backlog, circuits ouverts et file d’échec. La couverture sur 24 h est fournie pour l’ensemble éligible et pour la cohorte des comptes dus/tentés sur la période, avec leurs dénominateurs. Les unités de traitement comptent les tentatives persistées du worker, pas des coûts facturés. Le coût monétaire par fait accepté reste `null` tant qu’aucune facturation attribuable n’existe.

Commandes d’exploitation préparées, non démarrées en continu dans ce lot :

```powershell
backend/venv/Scripts/python.exe backend/manage.py run_account_watch --user-id <id> --limit 3
backend/venv/Scripts/python.exe backend/manage.py run_company_research --help
```

Le premier tick planifie des jobs et reprend les notifications ; le worker Research existant effectue les opérations HTTP sous bail. Une exécution périodique devra être configurée et observée dans le cadre de l’exploitation de l’étape 9. Aucun cron, service ou collecte réelle n’a été activé ici.

## Comparatif et agrégats

Le comparatif Gower utilise les attributs `employee_count`, `site_count`, `sector`, `city` seulement lorsqu’ils sont étayés et non contradictoires. Paramètres `gower.g8.v1` : poids unitaires, couverture minimale 0,5, distance maximale 0,4, âge maximal 365 jours et écart de dates maximal 90 jours. La date retenue est la plus ancienne entre début de validité de l’observation et captures des preuves : relire aujourd’hui un fait ancien ne le rajeunit pas. Une plage numérique nulle est exclue, sans fabriquer une similarité parfaite. Les périodes incompatibles sont exclues. Les plages sont calculées sur les dossiers autorisés du secteur ; les fiches de la même entreprise ne sont pas un pair du compte. La réponse publie attributs utilisés/omis, couverture et paramètres. Aucun pair pertinent implique une abstention ; aucun succès commercial supposé n’est transféré au compte. Ces seuils sont une politique technique initiale, pas une calibration métier indépendante.

Les agrégats sectoriels utilisent une fenêtre explicite de 30/90/180 jours pour les flux et une date d’état distincte pour le stock. La cohorte contient uniquement les comptes autorisés du secteur sélectionné. Le seuil est au minimum cinq comptes ; une cellule de moins de cinq contributeurs reste `null`. Les réponses agrégées sont anonymisées, sans IDs d’événements ni de dossiers. Une empreinte permet le rapprochement ; le service interne peut exposer les références pour les exercices de réconciliation.

Les flux comptent des comptes distincts ayant des événements admissibles. Le taux de gain porte sur les propositions de la fenêtre liées à une issue documentée, avec dénominateur distinct publié ; les issues non rattachées ne fabriquent pas un taux. Le stock n’admet que le parc vérifié du MSP sous ID/version catalogue. Le récurrent contractuel en USD/mois exige un montant et une unité présents dans l’extrait ; les coûts concurrents et les prix non cités sont exclus. Ce récurrent n’est pas du revenu encaissé. Réalisé, adoption, rétention et upsell restent inconnus lorsque factures, population éligible complète ou contrats liés manquent. Aucun zéro ne remplace un dénominateur nul ou une absence de suivi.

## Vérifications et limites

- **1 588 tests backend réussis**, dont **36 nouveaux tests G8**. Les 60 tests ciblés G8/transport avaient aussi réussi avant les dernières vérifications d’accès concurrent et de sortie du portefeuille. Le parcours strict couvre job → documents → ingestion → outbox → notification visible par l’API de l’écran ; deux faits acceptés pour deux opérations du worker, aucune collecte externe.
- **25 tests Flutter réussis**, analyse ciblée sans anomalie ; TypeScript, ESLint des deux fichiers Web et build Web réussis, 66 pages statiques générées. Les quatre états d’écran, inconnues et pagination sont implémentés ; aucun parcours navigateur connecté ni validation visuelle manuelle n’est revendiqué.
- Contrats G2/G5/G6/G7 et 12 contrôles structurels vérifiés ; audits d’architecture (496 fichiers) et design (374 fichiers) réussis. Le contrat G7 des événements est étendu de façon additive aux incidents et aux références catalogue/proposition.
- [Exercice sur portefeuille copié](intelligence-g8-copy.json) : 1 341 dossiers lisibles et autant de résultats, tous inconnus sans preuves suffisantes ; aucun historique transformé en inactivité. Sept requêtes pour la lecture groupée de ce jeu. Les 121 comptes éligibles sont suivis après deux inscriptions sans doublon. Aucun job lancé et couverture réussie à 0 %, coûts inconnus. Fichiers source et registre inchangés pendant cet exercice.
- [Restauration](recovery-g8.json) : migration 0016 appliquée, inversée puis réappliquée sur copies, trois nouvelles tables, volumes historiques conservés. Analysis restauré en 51,27 s avec budget de 180 s ; registre rejoué sans résurrection, services restaurés fermés, fichiers sources inchangés.
- [Vérification locale](local-g8-verification.json) : sauvegarde privée contrôlée, puis migration 0016 appliquée à la SQLite locale, sans dérive ni migration en attente. Les cinq surfaces de lecture authentifiées répondent 200 sans créer de donnée G8. Volumes historiques conservés, transport strict maintenu, token fournisseur absent et aucun worker lancé.

La production, la charge, la cadence réelle de collecte et les coûts facturés ne sont pas validés. Le corpus indépendant de 180 cas reste à annoter/arbitrer ; aucune précision commerciale n’est déduite des tests techniques. Le transport strict local reste requis, la réception fournisseur reste fermée sans jeton et aucun échange CRM réel n’a été déclenché.

G8 est livré et vérifié localement sur les projections V2. L’étape 9 doit organiser le pilote, la comparaison V1/V2, les flags de bascule et la surveillance ; elle nécessite l’autorisation suivante. Le retour arrière conserve les routes V1, désactive l’accès au nouvel écran et arrête les ticks/worker concernés ; les trois tables additives sont conservées. L’inversion destructive de 0016 n’est qu’un exercice sur copie, pas une procédure de retour arrière des données actives.
