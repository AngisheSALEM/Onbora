# Étape 3 — ingestion et reprise contrôlées

Livraison locale du 28 décembre 2026. Résultats de l’étape 2 admis dans l’historique avec l’accord de l’utilisateur. Aucune bascule de production ni étape 4 engagée.

## Comportement livré

- Transport additif `acquisition.v1` séparé du contrat Research 2.0 conservé. Il fournit le texte normalisé réellement conservé par Analysis, son empreinte, ses dates et les offsets des passages. Il ne reconstruit pas une page à partir des extraits de recherche.
- Admission déterministe : identité/attribution, document lu, URL publique, empreinte, expiration, passage exact et valeur présente dans le passage. Contacts professionnels et textes ressemblant à des instructions restent candidats à revoir ; aucun besoin ou achat n’est confirmé par cette ingestion.
- Documents, passages et observations alimentent le dossier commun. Les corrections humaines, les retraits et les versions concurrentes sont respectés. Les sources sont groupées sans déduire leur indépendance d’un simple domaine distinct.
- Diagnostics par job : découvert, lu, attribué, extrait, accepté, candidats et motifs par fait. Tentatives persistantes liées au job, phases, erreurs et abandon de bail visibles sans stocker les prompts ou les corps fournisseur dans le journal.
- Worker en deux phases : un appel HTTP par tick, bail vérifié à l’application, idempotence de création conservée, délai global de cinq minutes, budget de 120 ticks et trois erreurs transitoires consécutives. `Retry-After` entier/date HTTP borné, taille de réponse et durée de lecture limitées, redirections de credentials interdites.
- Rejeu borné via `replay_company_research --actor-id <admin>`, en vérification par défaut. `--limit` est borné à 50 et `--apply` crée un job enfant avec audit. Trois replays maximum par racine, contrôles du propriétaire et de sa file. Le rejeu reprend un job distant existant ou applique un résultat conservé ; il ne relance pas une nouvelle collecte.

## Activation et compatibilité

`ONBORA_RESEARCH_ACQUISITION_ENABLED=False` reste la valeur de compatibilité. Dans ce mode, les restitutions historiques conservent leur filtre 2.0 ; le nouveau dossier reçoit des candidats, sans déclarer ces faits étayés par un document complet. Les diagnostics distinguent `legacy_compatibility` de `verified_documents`.

Activer le nouveau transport après application de la migration Core et installation de l’extension Analysis jointe dans `integrations/analysis/g3`. Avec le flag actif, un endpoint absent ou un document manquant ne déclenche pas une promotion par le chemin historique. La projection métier ne reprend que les faits admis et des citations exactes ; le résultat initial reste accessible au propriétaire du job pour audit.

Le changement Analysis est préparé sur la branche locale isolée `core-ai-v2-ingestion-g3`, commit `c08a14d`, basée sur `8bf89d2`. Le checkout principal et la base Analysis originale ne sont pas modifiés. Le patch complet est livré dans le dépôt Onbora ; il n’est ni fusionné dans le dépôt fournisseur, ni déployé sur son serveur. Route ajoutée : `GET /api/v2/research-jobs/<id>/acquisition`, authentifiée selon le périmètre workspace existant et les règles d’expiration/suppression du fournisseur.

L’acquisition existante conserve ses protections de résolution publique et de connexion épinglée, redirections revalidées, bornes de pages, durée et budget fournisseur. Aucun ajout de cookies, de connecteur Agent-Reach ou de moteur de collecte parallèle : cet écart avec l’ancien document `etapes_scraping.md` suit la réutilisation du pipeline Analysis prévue par le plan V2. Les tests de collection existants restent obligatoires. La détection de texte suspect est une défense limitée ; les sources ne deviennent jamais des instructions exécutables dans la couche d’ingestion.

## Mesures locales

[Audit en lecture seule](ingestion-g3-audit.json) : 180 jobs stratifiés, dont 109 identités non trouvées, 70 probables et une ambiguë. 95 faits extraits, 87 retenus par l’ancien filtre, **46 admis avec document et passage vérifiables**, à partir de 84 documents encore conservés. 128 jobs n’ont plus de contenu conservé disponible. Les autres motifs comprennent passages absents, budgets de document, URL refusées, valeur absente du passage et contact à revoir.

Le taux d’admission baisse sous la politique plus stricte ; aucun gain de précision ou de taux d’acceptation n’est inventé. Le corpus indépendant n’étant pas annoté, G3 est validé techniquement sur les parcours testés, pas comme validation de qualité commerciale en production. Aucun fournisseur externe n’a été appelé par cet audit ; la base source est inchangée.

## Vérifications

Suite Core complète : 1 463 tests réussis. Tests ciblés après contrôle de la projection stricte : 33 réussis. Suite Analysis isolée : 242 tests réussis, incluant les nouveaux exports et les contrôles existants de collection, de quotas, d’accès, de suppression et de rétention.

[Exercice de restauration et de migration](recovery-g3.json) : migration `ai_core.0010` appliquée sur copie, retour aux migrations initiales et seconde application, aucune dérive de modèles, comptages applicatifs conservés. Sources Onbora/Analysis et registre Analysis inchangés. Les journaux et copies restent privés sous `backend/tmp`.

Les limites G0 sur double annotation indépendante et exploitation réelle demeurent. Les nouveaux résultats attendent leur admission explicite dans l’historique.
