# Dispositif longitudinal G10 — préparation

29 décembre 2026. Statut : dispositif préparé, collecte désactivée. La [politique proposée](../../backend/resources/evals/longitudinal_collection_g10_v1.json) prévoit 540 jours pour les seules observations structurées et un horizon de gain documenté de 90 jours. Cette proposition technique attend une approbation explicite avant collecte ; l’admission d’un résultat à l’historique n’active pas cette conservation. Les copies de textes G2 restent plafonnées à 90 jours.

## Données et provenance

Trois tables sont ajoutées par 0018 : `ForecastCollectionPolicy`, `ForecastAnchor`, `ForecastOutcome`. L’approbation est liée à l’instance MSP, au contenu exact de la politique, à un administrateur actif, à une référence et à une date serveur. Elle n’est pas insérée par migration. Elle autorise une période de collecte bornée à 540 jours ; elle ne valide aucune prédiction.

Une proposition revue produit une observation uniquement si le flag de collecte et l’approbation sont actifs. La capture s’exécute dans la transaction de validation G7, après la validation de la source, du dossier G2 et de la décision G5. Les dates d’ingestion et de revue doivent correspondre à cette validation ; les revues anciennes, dates de survenue inconnues, captures tardives ou dossiers déjà terminaux sont refusés. Aucun import rétroactif n’est fourni.

L’observation contient six variables numériques et leurs inconnues, les UUID internes de liaison, empreintes de document/dossier/décision, horodatage de capture et expiration. Ni nom, citation, audio, montant, statut de closing ou probabilité n’entre dans les variables. Les empreintes couvrent aussi les métadonnées de dates, compte, proposition et approbation : déplacer rétroactivement un ancrage invalide son intégrité.

Une issue gagnée/perdue est enregistrée séparément au moment de sa validation, avec référence explicite à la proposition, même compte et service cohérent, déclaration client et G5 WON/LOST correspondant. Un silence ne devient pas une perte ; un événement compensé cesse de contribuer. Les variables de la proposition restent immuables après l’issue. Les sources originales demeurent sous leurs politiques propres : leurs citations ne sont pas archivées dans le dataset. La qualité des labels devra être revue pendant que les preuves sont encore disponibles, puis validée indépendamment avant toute prédiction.

## Expiration, retrait et restauration

Le registre existant distingue désormais `expiry` et `withdrawal`. Les lecteurs canoniques continuent de bloquer les deux cas et d’effacer les textes/projections habituels. Les anciennes entrées sans motif sont traitées comme retraits explicites, sans interprétation moins protectrice.

L’expiration normale à 90 jours efface la copie de texte ; seule l’attestation structurée déjà capturée sous approbation peut subsister jusqu’à sa propre limite de 540 jours. On ne recrée ni citation, ni décision commerciale depuis cette attestation. Le dataset longitudinal est réservé à l’évaluation interne, sans endpoint Web/mobile.

Un retrait explicite invalide immédiatement le compte pour l’évaluation et efface ses observations et issues lors du traitement/rejeu du retrait. La règle est volontairement conservatrice : tout retrait explicite d’une source du compte exclut ses observations longitudinales. Un retrait peut renforcer un ancien motif d’expiration, même si le texte est déjà effacé. Le registre reste extérieur aux sauvegardes ; une restauration ne réautorise pas ces observations. Le lecteur vérifie aussi le registre et les ACL avant de restituer les lignes.

Les observations dépassant leur propre durée sont exclues de la lecture puis effacées par la purge explicite. Avant activation, l’opérateur devra prévoir une purge régulière, le rejeu des retraits après restauration et les droits sur sauvegardes. Aucune tâche continue n’est lancée dans ce lot. Les exports individuels longitudinaux sont désactivés pour éviter des copies échappant à ces règles. Un essai éventuel reste en mémoire et ne publie que des métriques agrégées ; aucun modèle n’est chargé par le runtime métier.

## Calendrier préenregistré

Le calendrier dépend de la véritable date d’approbation, sans la réécrire a posteriori. Chaque partition dure 120 jours : entraînement J0–J120, validation J120–J240, calibration J240–J360, test J360–J480. Horizon entier de 90 jours et connaissance du label avant fin de partition restent obligatoires ; les ancrages qui traversent les bornes sont purgés. Un compte appartient à sa première partition et ne contribue qu’une fois.

La politique et ses quatre durées sont fixées avant les labels. Le protocole produit à l’approbation lie l’UUID et l’empreinte de cette approbation aux bornes exactes. Il est un plan futur, rejeté à l’exécution jusqu’à la coupure J480. Le lecteur refuse une modification des fenêtres pour choisir un meilleur score. Les observations les plus anciennes ont alors moins de 540 jours, ce qui lève l’incompatibilité technique de conservation pour ce nouveau chemin ; l’ancien protocole basé sur des textes vivants reste refusé.

Ces durées ne sont pas une promesse de validation à J480 : données réelles, deux classes dans chaque partition, censure, sélection, calibration, incertitude et validations métier/statistique distinctes restent nécessaires. Aucune période historique ne peut être remplie artificiellement. La date d’activation réelle conditionne le début des observations, pas la date de ce document.

## Commandes et activation distincte

Depuis `backend`, inspecter sans changer l’état :

```powershell
.\venv\Scripts\python.exe manage.py forecast_collection --user-id <ADMIN>
```

Après validation explicite de la politique, une opération administrateur peut enregistrer l’approbation et obtenir le plan horodaté :

```powershell
.\venv\Scripts\python.exe manage.py forecast_collection --user-id <ADMIN> --approve resources/evals/longitudinal_collection_g10_v1.json --approval-reference <REFERENCE_VALIDEE>
```

Cette commande ne modifie pas l’environnement. Le flag `ONBORA_FORECAST_COLLECTION_ENABLED=True` constitue une seconde activation explicite, absente par défaut. Une seule des deux conditions ne suffit pas. Aucune de ces deux activations n’est exécutée dans ce lot. Il faudra faire coïncider le démarrage approuvé avec le calendrier retenu ; une activation tardive laisse des données manquantes, sans déplacement automatique des bornes.

Prévoir ensuite, sous administrateur, la purge et le rejeu des retraits :

```powershell
.\venv\Scripts\python.exe manage.py forecast_collection --user-id <ADMIN> --purge
```

Une fois le calendrier arrivé à maturité, un fichier de protocole conservé lors de l’approbation peut être évalué :

```powershell
.\venv\Scripts\python.exe manage.py evaluate_conversion --user-id <ADMIN> --protocol <PROTOCOLE_CONSERVE.json> --longitudinal
```

L’audit n’entraîne rien par défaut. `--fit` demande un essai explicite sous les conditions G10 ; `--export-private` est refusé pour cette source. `serving_allowed=false` et `conversion_probability=null` restent imposés. La collecte est indépendante d’une autorisation de déploiement G9 ou de publication G10.
