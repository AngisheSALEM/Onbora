# Étape 4 — recherche évaluée et index parallèle

Livraison locale du 28 décembre 2026. Résultats de l’étape 3 admis dans l’historique. Extension Analysis installée dans son checkout principal local par le commit `d6be37e` (contenu de `c08a14d`). Aucun déploiement du serveur distant ou push du dépôt Analysis n’est annoncé.

## Activation stricte

La configuration locale des deux fichiers `.env` utilise `ONBORA_RESEARCH_ACQUISITION_ENABLED=True`. La base SQLite locale a été sauvegardée dans un répertoire privé neuf, puis les migrations ont été appliquées avant activation. Contrairement aux exercices précédents sur copies, cette opération modifie volontairement le schéma applicatif local, conformément à la demande d’installation/activation.

La route Analysis installée `/api/v2/research-jobs/<id>/acquisition` a été vérifiée sur l’application locale avec l’identité configurée : réponse authentifiée 200, refus anonyme 401, contrat acquisition.v1. Aucun appel de collecte. La vérification est en processus Django ; aucun redémarrage de serveur/worker en cours ni configuration de production n’est attesté. Les nouveaux processus locaux chargent le flag activé. Les profils de tests forcent séparément le mode de compatibilité, les tests stricts utilisant leur override explicite.

Preuves : [activation](strict-activation-g4.json), [vérification](strict-verification-g4.json), sauvegardes et logs privés sous `backend/tmp`. L’outil d’activation refuse un moteur ou fichier autre que la base SQLite locale attendue.

## Recherche livrée

- Baseline BM25 exacte, version `bm25.unicode.v1`, normalisation lexicale Unicode explicite. L’ancien mécanisme est nommé correctement : projection lexicale hashée 768 dimensions et cosinus ; ce n’est pas un encodeur dense appris.
- Index `RetrievalIndexRevision` parallèle par compte et version de dossier ; migration additive 0011. Le rebuild est relançable et conserve les clés de version. Pas de pgvector/HNSW requis pour cette baseline.
- Texte original, offsets Unicode, document/version/empreinte, statut, origine, expiration et version de découpage `exact-span.v1` conservés. Chaque preuve entière reste indivisible ; pas de plafond de six faits. Budget de contexte de 8 000 caractères, configurable dans le service entre 256 et 32 000, requête limitée à 2 000 caractères.
- Les contre-preuves des contradictions liées aux résultats sont conservées en priorité, même sans terme commun avec la requête. Si elles ne tiennent pas dans le budget, `counter_evidence_complete=False` et `truncated=True` rendent cette limite explicite. Une requête sans correspondance ne retourne pas des contre-preuves arbitraires.
- Accès, portée, empreintes, versions et expirations sont vérifiés avant lecture et après classement ; aucune réponse en cache partagée entre utilisateurs. Les références d’index incohérentes sont refusées. Une suppression de source efface les index du compte et les lectures d’anciennes versions restent fermées.
- Corpus séparés : `search_account`, `search_catalog` sur versions d’offres, et `search_internal` sur rapports/briefings explicitement autorisés. Les identifiants et valeurs quantitatives restent dans le dossier structuré ; aucune recherche lexicale n’est présentée comme comparaison arithmétique.
- Route additive authentifiée `POST /api/ai/dossiers/<id>/search/` et alias `/api/v1/ai/`. Aucune bascule automatique des écrans existants. Commande `build_canonical_search --actor-id <admin>` en vérification par défaut, curseur `--after-id`, lots bornés 1–500 et `--apply` explicite.

## Mesures et choix retenu

[Benchmark technique FR/EN](retrieval-g4-benchmark.json) : 12 requêtes rédigées pour six documents contrôlés, sans annotation indépendante. BM25 et l’ancien hash lexical obtiennent tous deux Recall@3, MRR@3 et nDCG@3 de 1 dans ce jeu simple ; BM25 prend environ 0,05–0,06 ms contre 1,9–2 ms pour le calcul de la référence hashée. Ce microbenchmark de classement en mémoire ne mesure ni une API complète ni la charge de production ; aucun gain de pertinence métier n’en est déduit.

Les candidats [BGE-M3](https://huggingface.co/BAAI/bge-m3) et [multilingual E5 large](https://huggingface.co/intfloat/multilingual-e5-large) ont été examinés sur leurs fiches officielles : licence MIT, vecteurs de 1 024 dimensions ; contexte maximal annoncé respectivement 8 192 et 512 tokens. Ces espaces seraient distincts du hash 768D existant et exigeraient révisions, découpage et index propres. Aucun vecteur de modèles différents n’est mélangé.

`sentence_transformers` et les poids de ces modèles ne sont pas installés dans l’environnement vérifié. Aucun téléchargement de poids, service externe d’embedding ou coût fournisseur n’a été engagé. Dense, RRF et reranking ne disposent donc pas d’une comparaison empirique recevable sur le corpus G0. Conformément à G4, **la baseline BM25 est retenue et l’hybride reste désactivé**. Le corpus métier de 180 cas attend toujours la double annotation ; sa précision, la couverture réelle des contre-preuves et les SLO de production ne sont pas déclarés validés.

## Backfill et vérification

[Exercice sur copie G2](retrieval-g4-copy.json) : 1 341 comptes et 1 341 révisions d’index, 64 passages, dont 26 index non vides lus ; second passage sans doublon. La faible couverture documentaire reflète les données présentes et n’est pas masquée par des documents fabriqués. Retour de migration 0011 puis seconde application réussis sur copie. Aucun appel réseau.

[Exercice de restauration](recovery-g4.json) : graphes/migrations cohérents, modèles sans dérive, restauration et suppressions Analysis rejouées, sources de cet exercice inchangées. L’activation locale et son backup sont distingués de cet exercice.

Tests : suite backend complète et tests ciblés de recherche, dont lecture après retrait/réaffectation/expiration, absence de plafond de six preuves, budget, référence d’index forgée et conservation d’une contre-preuve sans terme de requête. Audits architecture/design et gel des contrats exécutés. Les compteurs définitifs figurent dans `unit_tests_plan.md`.

L’étape 5 n’est pas commencée. Les résultats nouveaux attendent leur admission explicite dans l’historique.
