# Reprise des réserves G9 et G10

29 décembre 2026. Révision de départ : `a1d8c62477e9df43779694f20ab5786b2182c7cf`. Les résultats acceptés de l’étape 10 sont inscrits à l’historique. Statut de ce lot : corrections locales et préparation des preuves réalisées, résultats à valider ; **G9 et G10 restent bloqués**. Il ne s’agit pas d’une levée globale des réserves.

## Résultats concrets

| Réserve | Travail effectué | Situation après contrôle |
|---|---|---|
| Accès Render | Deux appels au plugin, y compris après le retour utilisateur ; présence du plugin et absence de CLI/clé locale vérifiées | `USER_NOT_LOGGED_IN` ; aucun espace, service ou déploiement inspecté |
| Corpus indépendant | Empreinte des 180 cas vérifiée, 138 développement et 42 test, 95 faits proposés à contrôler ; deux grilles privées séparées préparées | 0 annotation A, 0 annotation B, 0 arbitrage ; aucun relecteur désigné |
| Version évaluée | Le corpus est issu des anciens pipelines Analysis ; la préparation n’est pas confondue avec une mesure de la version déployée | Une évaluation liée à la release courante reste nécessaire |
| Exploitation G9 locale | Nouvel audit sur copie en lecture seule : aucune migration en attente, aucun avis KAM ni mesure de surface | Disponibilité du runtime local vérifiée ; exploitation et charge Render inconnues |
| Maturité G10 | Incompatibilité entre conservation, horizon et fenêtres identifiée ; contrôle préalable ajouté à l’évaluation et à la revalidation d’artefacts | Protocole V1 explicitement refusé, sans changer son horizon ni la conservation |
| Historique G10 | Nouvelle lecture de 1 341 comptes ; 0 événement et 0 revue canonique | Aucun dataset d’entraînement et aucun score statistique établi |
| Intégrité des artefacts | Empreinte du dataset de référence vérifiée avant de calculer une dérive ; un fichier altéré est refusé | Correctif livré et testé |
| Régression et confidentialité | Tests isolés et audits ; sources, copie et registre inchangés, aucun texte ajouté aux grilles | Contrats publics conservés à `null`, aucun échange ni déploiement |

Preuves : [accès Render](render-access-g9-followup.json), [corpus et grilles](review-readiness-g9.json), [nouvel audit G10 et runtime local](forecasting-g10-readiness-copy.json). Les anciens rapports acceptés restent conservés ; le script d’audit exige désormais un nouveau chemin de rapport.

## Correction de conception G10

Le lot précédent constatait l’absence de données matures. La revue complémentaire trouve aussi une incompatibilité structurelle : `register_document` plafonne les preuves à 90 jours après capture, tandis que le protocole exige un horizon révolu de 90 jours. L’ancrage ne peut précéder la capture. À maturité, le document parent est donc déjà expiré et le dataset le refuse légitimement. Les tests précédents de gains/pertes utilisaient des captures historiques modifiées sans rapprocher leur expiration, ce qui masquait cette contrainte. Ces données de test sont corrigées ; elles ne prouvaient aucune possibilité d’entraînement réel à 90 jours.

Les fenêtres aggravent ce problème : à la coupure du protocole V1, même la source d’entraînement la plus récente admissible aurait au moins **1 001 jours**, contre un maximum de 90. Réduire seulement l’horizon ne réparerait pas ces fenêtres. Ajouter des événements ou attendre ne suffit donc pas à franchir G10 sous le protocole actuel.

La limite de 90 jours est désormais partagée entre le dossier et le contrôle d’évaluation ; sa valeur et le comportement métier de conservation restent identiques. Le dataset refuse aussi une durée incohérente dépassant cette politique. Les calculs et la séparation temporelle sont exercés dans les tests avec un calendrier court compatible, sans remplacer la cible métier à 90 jours. Un artefact ancien ne contourne pas le nouveau contrôle.

Le prochain travail G10 exige un choix explicite sur les données longitudinales : définir des observations structurées minimales enregistrées à la véritable date de prédiction, leur durée propre, leur source d’autorité pour les issues, les droits et le retrait des dérivés/modèles ; faire valider cette politique avant d’activer cette collecte. Il faudra alors préenregistrer un calendrier compatible et attendre des issues réellement observées. Aucune table de collecte durable, prolongation de conservation ou réutilisation d’extraits expirés n’est introduite ici. Il est interdit de modifier rétroactivement la date de connaissance pour remplir les fenêtres historiques.

## Intervention nécessaire pour poursuivre

1. **Render** : terminer l’authentification du plugin déjà présent puis identifier l’espace Onbora. L’installation du plugin n’atteste pas une session connectée. L’accès navigateur OAuth est décrit dans la [documentation Render](https://render.com/docs/mcp-server). L’inventaire sera en lecture seule avant examen d’un plan de ressources, de restauration et de déploiement. Aucun secret n’est à transmettre dans le chat.
2. **Revue** : désigner deux personnes distinctes et le responsable du pilote KAM. Les grilles sont dans `backend/private/core-ai-review-g9-20261229/`, sans citations ni réponses préremplies ; le corpus source reste dans `backend/tmp/core-ai-review-g0/`. Chacun annote séparément, contrôle les sources originales encore autorisées et indique les cas invérifiables ; arbitrer ensuite les désaccords. Le corpus historique ne constitue pas une preuve sur la release actuelle. Aucun message n’a été envoyé à des tiers.
3. **Pilote et exploitation** : une fois les preuves G9 obtenues et la cible vérifiée, mesurer réellement la charge et les fournisseurs, tester la restauration/retour arrière sur la cible, puis observer le pilote au moins 24 h et recueillir une revue KAM. Les métriques absentes restent inconnues, aucun retour KAM n’est rempli par l’assistant.
4. **Données prédictives** : identifier la source vérifiable des propositions et contrats, puis valider le dispositif longitudinal décrit ci-dessus. Le contenu d’un autre environnement n’est pas présumé vide à partir de la copie locale. Les critères métier/statistiques distincts et l’essai sans effet sur les décisions restent obligatoires.

La demande d’accès et celle portant sur les relecteurs/la source d’historique ont été présentées pendant les travaux. Le retour reçu indique l’utilisation du plugin ; le nouvel appel reste non authentifié. Aucun choix d’espace, relecteur, source d’historique ou nouvelle politique de conservation n’est présumé accepté.

## Vérifications et retour arrière

La matrice de tests est maintenue dans `unit_tests_plan.md`. Aucun schéma Django, flag d’acquisition, permission d’échange, mode de déploiement ou processus actif n’est changé. Les grilles sont des fichiers privés vierges, pas des annotations soumises. Les probabilités restent `null`. Pour suspendre ces travaux, ne pas lancer les outils hors ligne et conserver les barrières existantes ; aucun rollback de base, suppression métier ou retour à un ancien score n’est nécessaire.

Vérifications exécutées : **56 tests ciblés réussis en 3,474 s ; 1 679 tests backend réussis en 49,397 s**, dont quinze nouveaux tests sur ce lot. Douze contrôles structurels et contrats G2/Research vérifiés ; aucune migration générée. Audits complets réussis : 522 fichiers Python backend et 375 fichiers UI. Aucun changement d’interface et aucune nouvelle exécution Web/Flutter revendiquée.
