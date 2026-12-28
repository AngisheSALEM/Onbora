# Étape 0 — décisions et réserves au 28 décembre 2026

L'utilisateur a admis les résultats P0 (`2f1eb14`) et demandé la levée des réserves puis l'étape 2. L'assistant, désigné responsable des validations, a effectué les décisions et contrôles ci-dessous. **G0 n'est pas déclaré intégralement franchi** : une annotation indépendante et la vérification de l'environnement de production ne peuvent pas être remplacées par une décision de l'assistant.

## Réserves traitées

| Réserve | Décision / preuve | Statut |
|---|---|---|
| Hébergement et propriétaire | Un MSP par instance ; validation technique/métier/exploitation déléguée par l'utilisateur | Levée dans le cadrage retenu |
| Contrats | 15 définitions de conception figées par empreinte ; contrat runtime `dossier.v2.1` généré depuis les types exécutables ; Research 2.0 conservé | Gel du périmètre de conception et du runtime G2 effectué |
| Validation de forme | Trois schémas, exemple positif et huit cas négatifs ; 12 contrôles. Les références entre entités sont aussi contrôlées en application | Vérifiée localement |
| Mapping existant/cible | [Architecture G2](ETAPE_2_ARCHITECTURE.md) : sources conservées, projection canonique séparée des profils conversationnels, revues historiques préservées | Décidé et implémenté |
| Conservation technique | Politique `dossier.retention.v1` ci-dessous, expiration et retrait avec registre indépendant du rollback de base | Décidée et testée sur le périmètre dossier |
| Identité Analysis | Jeton configuré reconnu dans le registre local, identité active, permissions création/lecture/annulation présentes ; empreinte du workspace conservée sans exposer son nom ou le jeton | Liaison locale vérifiée |
| API Analysis sur restauration | Lecture V2 authentifiée réussie sur copie restaurée ; même lecture anonyme refusée. Admission/collecte restent fermées | Vérifiée en processus Django, sans serveur/worker actif |
| Restauration et migrations | Graphes, application/retour/seconde application, sauvegarde/restauration et rejeu de suppression Analysis ; fichiers sources inchangés | Vérifiés sur copies |
| Corpus de revue | 180 dossiers tirés de 431 jobs publics terminés ; 138 développement, 42 test ; regroupement par entreprise lorsque son identifiant existe | Corpus préparé, pas encore annoté |

Preuves : [gel des contrats](contracts.freeze.json), [liaison Analysis](analysis-binding.json), [manifest de revue](review-manifest.json), [restauration finale](recovery-g2-final.json).

Le nom historique `core-ai-v2.draft.schema.json` et son identifiant `draft1` sont conservés pour éviter de modifier silencieusement les références déjà publiées. Le manifest `g0.contracts.1` fige ces 15 frontières de conception. Il ne les branche pas toutes au runtime : le dossier utilise son contrat propre, plus restreint, `dossier.v2.1`. Les contrats cible de score, embedding, événements complets et décision opérationnelle seront intégrés aux étapes prévues avec adaptation/version explicites. Un gel de schéma ne prouve pas une assertion commerciale.

## Politique technique dossier.retention.v1

- Les nouvelles copies de textes du dossier ont une expiration explicite, plafonnée à 90 jours après capture. Une durée inférieure est possible ; aucun allongement implicite par simple relecture. Cette limite est un choix technique prudent, pas une conclusion juridique.
- Aucun audio brut n'est stocké dans le dossier. Aucun texte du dossier n'est envoyé à un fournisseur par cette couche. Les traitements vocaux et durées des enregistrements métier historiques gardent leurs politiques distinctes, à contrôler avant production.
- Les passages et observations hérités ne changent pas de statut documentaire par migration. Les originaux CRM/visite demeurent les sources métier ; leur destruction relève d'une suppression métier autorisée, distincte du retrait d'une copie dérivée du dossier.
- À expiration, la lecture historique concernée est fermée. La commande de purge est bornée et propose un mode de vérification. Un retrait efface les textes/citations dérivés, neutralise les assertions dépendantes, retire les snapshots/décisions historiques et invalide les copies de briefing/scoring/retrieval concernées.
- Le registre de retraits conserve seulement scope, identifiant de compte et clé de source ; il demeure indépendant des sauvegardes de base afin de rejouer les retraits. Son accès et sa conservation doivent être protégés pendant la vie de l'instance. Il ne contient ni extrait ni credential.
- En exploitation (`DEBUG=False`), un registre absent bloque les opérations qui en dépendent. Provisionner le fichier initial vide sur un volume durable, privé et partagé entre les processus de l'instance ; conserver **le registre courant**, jamais celui d'une ancienne sauvegarde, lors d'une restauration. Sa disponibilité et ses permissions sur l'infrastructure réelle restent à vérifier.

Ce choix autorise les développements locaux réversibles du dossier ; il ne certifie pas une politique globale de conservation des CRM, visites, conversations, sauvegardes et fournisseurs.

## Réserves qui restent ouvertes

1. **Double annotation indépendante et arbitrage** : le corpus de 180 cas est prêt dans un répertoire privé ignoré par Git. Les annotations A/B et l'arbitrage sont vides. L'assistant ne s'attribue pas deux revues indépendantes. Aucun score de précision, seuil d'acceptation ou calibration commerciale n'est publié.
2. **Exploitation réelle** : le registre et l'API restaurée prouvent la configuration locale inspectée, pas les secrets, processus, volumes, quotas, coûts, modèles, fournisseurs ou reprises de production. Aucun accès opérationnel permettant de les vérifier n'a été établi dans ce lot.

L'étape 2 a été réalisée comme lot local/additif explicitement autorisé, avec ces réserves visibles et sans bascule utilisateur. Ce travail ne constitue pas une levée fictive de G0. Le passage à un pilote ou une bascule reste conditionné aux preuves manquantes.
