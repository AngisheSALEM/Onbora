# Protocole G10 — prédiction conditionnelle, version 1

Date : 29 décembre 2026. Statut : protocole technique proposé avant toute mesure sur des issues métier ; validation statistique et métier distincte encore requise. Le [JSON versionné](../../backend/resources/evals/conversion_protocol_g10_v1.json) fixe dates, seuils et graine. Modifier ces choix après observation des scores exige une nouvelle version et un nouveau test indépendant. Aucun résultat de test ne permet d’activer le service de probabilités dans ce lot.

**Revue complémentaire G9/G10 : protocole V1 incompatible avec la conservation actuelle.** Un horizon complet de 90 jours atteint déjà l’expiration maximale des preuves, et les fenêtres exigeraient des sources d’entraînement d’au moins 1 001 jours à la coupure. `protocol_readiness` refuse désormais ce protocole avant tout entraînement, même si un fichier contient des labels. La cible n’est pas raccourcie et la conservation n’est pas prolongée automatiquement. Un dispositif longitudinal autorisé et un nouveau calendrier restent à définir ; voir [le suivi des réserves](RESERVES_G9_G10_SUIVI.md).

**Préparation suivante :** un [chemin longitudinal distinct](DISPOSITIF_LONGITUDINAL_G10.md) est désormais livré avec collecte désactivée, données structurées sous politique à approuver, calendrier fixé à cette approbation et contrôles de retrait. Il n’autorise pas ce protocole V1 à rouvrir des textes expirés. Pour cette nouvelle source, les exports individuels privés sont refusés ; aucune copie durable d’un modèle n’est publiée par ce lot.

## Cible et population

Unité d’analyse : première proposition canonique revue par compte dans les fenêtres du protocole, pour un seul MSP par instance. L’ancrage est la disponibilité enregistrée de sa validation : maximum entre ingestion de l’événement, revue humaine, capture du document parent, création du snapshot et création de la décision G5. Un compte déjà terminal est exclu. Une ancienne proposition importée tardivement n’est jamais présentée comme connue avant son ingestion. Les horodatages ne prouvent pas à eux seuls l’heure exacte du commit ou l’exhaustivité de l’alimentation du CRM.

Cible : gain documenté dans les 90 jours suivant l’ancrage. Le label 1 exige une issue gagnée explicitement reliée à l’UUID de la proposition et un G5 WON vérifié. Le label 0 exige une perte explicite reliée et un G5 LOST. Les références de compte et de service doivent être cohérentes. Une signature sans liaison à la proposition ne permet pas une jointure implicite par entreprise.

Les opportunités ouvertes, silencieuses, refusées sans clôture, d’horizon incomplet, d’issue contradictoire, antérieure à l’ancrage, hors horizon ou non vérifiable restent censurées. Même une issue déjà observée n’entre dans un jeu qu’une fois l’horizon entier écoulé. Une correction connue à la coupure annule l’événement original. La révocation actuelle des preuves reste prioritaire sur une ancienne copie autorisée.

L’évaluation sur seules issues documentées ne suffit pas à identifier la probabilité sur toute la population des propositions. Toute censure ou sélection de sources rejetées bloque le candidat statistique en attendant un examen distinct du mécanisme de censure et de la complétude des issues. Aucun zéro n’est imputé pour combler ce manque. Les métriques éventuelles seraient conditionnelles à cette population documentée.

## Données admissibles et séparation

Lecture seule des événements G7, de leurs revues validées, des décisions G5 et snapshots G2 immuables. Vérification des empreintes, contrats, preuves, dates et retraits. Aucun backfill ni reconstitution depuis le statut courant. Des dates manquantes ne sont pas inventées. Les ACL sont vérifiées au chargement puis avant restitution.

Six variables fixes : budget confirmé, décideur vérifié, échéance confirmée, acceptation commerciale, ouverture d’opportunité, couverture de besoins confirmés plafonnée à cinq. Chaque variable a un indicateur de donnée manquante ; une inconnue reste distincte de faux. Seuls des faits étayés et disponibles à l’ancrage entrent dans le vecteur. Signature, perte, clôture, montants, identité, citations et signaux postérieurs sont exclus. La couverture est un indicateur de complétude, pas une probabilité.

| Partition | Début inclus | Fin exclue | Usage |
|---|---|---|---|
| Entraînement | 2023-01-01 | 2024-07-01 | Estimer les paramètres |
| Validation | 2024-07-01 | 2025-01-01 | Choisir la pénalisation |
| Calibration | 2025-01-01 | 2025-07-01 | Ajustement monotone des probabilités |
| Test | 2025-07-01 | 2026-12-01 | Mesure finale seulement |

Coupure d’audit : 2026-12-29 à 00:00 UTC. L’horizon et la connaissance du label doivent être entièrement compris avant la fin de leur partition. Un compte appartient à sa première fenêtre ; ses propositions suivantes sont purgées, même si la première est censurée ou traverse une borne. Cela évite une sélection du premier succès connu et garantit une observation au maximum par compte dans l’évaluation. Les dates sont comparées comme instants, avec fuseau obligatoire.

Ces fenêtres sont explicites et ne sont pas déplacées automatiquement pour remplir les partitions. Sans les deux classes dans chaque partition, l’entraînement est refusé. De futures données nécessiteront un nouveau protocole chronologique ; le présent calendrier n’est pas un entraînement continu.

## Baselines, métriques et incertitude

Fréquence d’entraînement lissée Beta(1,1), constante sur le test ; régression logistique L2 déterministe avec pénalisation parmi 0,01 / 0,1 / 1, choisie exclusivement au Brier de validation. Ajustement de Platt à pente non négative sur la seule partition de calibration. Le test ne sélectionne ni variable, modèle, pénalité, seuil ou transformation. Aucun modèle complexe n’est justifié par les preuves actuelles.

Brier moyen, log loss avec bornage numérique à 10^-12 et average precision non interpolée, regroupant les scores ex aequo. Cette convention de PR-AUC suit la [définition de l’average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html). Un bon score propre ne suffit pas à démontrer la calibration ; celle-ci est évaluée séparément conformément à cette [distinction](https://scikit-learn.org/stable/modules/calibration.html).

Calibration : dix intervalles de largeur égale, fréquence observée, moyenne prédite, intervalle de Wilson à 95 % et ECE pondérée. Une observation par compte évite de traiter plusieurs propositions du même compte comme indépendantes dans ces intervalles. Bootstrap apparié par compte, 1 000 répétitions, graine 1729, différences candidat moins fréquence et intervalles percentiles à 95 %. La fréquence est celle de l’entraînement ; l’incertitude conditionnelle au modèle ajusté ne couvre pas toutes les variations possibles du réentraînement.

Conditions techniques fixées : borne supérieure du delta Brier strictement négative, delta log loss non positif, borne inférieure du gain AP strictement positive ; au moins 95 % de répétitions contenant les deux classes ; ECE ≤ 0,10 ; largeur de chaque intervalle de calibration ≤ 0,20. Aucun nombre arbitraire de contrats n’autorise une publication. Les effectifs de chaque classe, les intervalles et la stabilité doivent effectivement étayer le résultat.

Segments prévus : couverture de variables inférieure à 50 %, ou au moins 50 %. Pour chaque segment représenté, les deux classes et l’ECE sont contrôlées. Aucun résultat sectoriel ou par taille n’est extrapolé ; une future extension de segments demandera un protocole distinct. Dérive : variation totale ≤ 0,20 entre distributions d’entraînement et test, cinq classes fixes par variable et une classe dédiée aux inconnues. Une distribution vide est inconnue.

## Exécution, surveillance et retour à null

Depuis `backend`, avec un administrateur actif et le bon environnement :

```powershell
.\venv\Scripts\python.exe manage.py evaluate_conversion --user-id <ID_ADMIN> --protocol resources/evals/conversion_protocol_g10_v1.json
```

Par défaut : audit agrégé en lecture seule, sans apprentissage ni fichier de modèle. `--fit` demande explicitement un essai local ; les quatre partitions doivent être admissibles. `--export-private` écrit un nouveau dossier sous `backend/private/forecasting/`, ignoré par Git, contenant protocole, variables/labels, rapport et candidat éventuel. Aucune citation, nom de compte ou secret n’y est exporté ; les identifiants de preuves et de propositions restent des données privées.

`--check-candidate <DOSSIER_PRIVE>` reconstruit le dataset depuis les sources actuellement autorisées, vérifie les empreintes du candidat, du protocole, de la population et du MSP, puis mesure la dérive par rapport au dataset conservé. Sources modifiées, retrait, changement de protocole ou corruption invalident l’artefact. Les empreintes ne sont pas une signature d’approbation indépendante. Les fichiers périmés doivent suivre la politique de rétention privée ; ne pas les réintroduire depuis une sauvegarde après retrait.

Le runtime Web/mobile ne charge aucun de ces modèles. Aucun cron, worker d’apprentissage ou nouvelle dépendance n’est installé. `serving_allowed=false`, `production_gate_passed=false` et `conversion_probability=null` restent imposés, même pour un candidat statistiquement admissible. Le retour sûr est donc déjà `null`, sans restauration d’un ancien score.

Un futur lot de mise en service doit apporter les validations métier/statistique distinctes, un registre d’approbations lié à la version, un essai sans effet sur les décisions, une surveillance régulière sur données matures et un rollback éprouvé sur la cible. Aucun déploiement en observation n’est déclaré réalisé ici. G9 demeure une condition indépendante de la production.
