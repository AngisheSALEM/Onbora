# Core AI V2 — contrats et matrice d'accès préparatoires

Statut initial conservé ci-dessous ; complément du 28 décembre : les 15 frontières de conception sont figées par `contracts.freeze.json`, le dossier runtime utilise `dossier.v2.1` et Research conserve son contrat. La matrice d'accès est retenue pour G2 et contrôlée avant/après lecture. Voir [les décisions G0](G0_DECISIONS_ET_RESERVES.md) et [l'architecture G2](ETAPE_2_ARCHITECTURE.md) pour les choix effectifs de conservation, de mapping et leurs limites. Le gel de conception ne branche pas les contrats des étapes futures au runtime.

## 1. Compatibilité et versions

Le contrat serveur-à-serveur courant est `backend/resources/contracts/research-v2.schema.json`. Sa structure est identique à l'export `docs/schema-v2.json` du dépôt Analysis `8bf89d2`. Conserver ce contrat pendant la migration ; toute extension requiert une nouvelle version ou un adaptateur négocié. Ne pas renommer son `schema_version` en version du Core.

Les contrats conversationnels actuels portent `1.0` ; la proposition de décision porte `decision.v2.draft1`. La révision du schéma, celle du dossier, du catalogue, du prompt, du modèle et de la politique sont des dimensions distinctes.

L'enveloppe préparatoire utilise `scope_id`, `enterprise_id` et des IDs opaques. L'utilisateur a retenu **un seul MSP par instance**, après réexamen du choix provisoire multi-MSP. `scope_id` désigne donc le contexte stable de cette installation, résolu côté serveur depuis sa configuration ; ce n'est ni un sélecteur de MSP fourni par le client, ni le répertoire Dynamics. Il n'est pas encore disponible sur toutes les tables. Les modèles catalogue n'appartiennent pas à une entreprise cliente ; les schémas reflètent cette exception.

Un même code est déployé séparément pour chaque MSP. Base, fichiers, credentials, index, files de jobs et espaces de cache doivent être séparés par instance ; un stockage ou cache mutualisé exige un espace distinct non modifiable par le client. Aucun worker d'une instance ne consomme les tâches d'une autre. Les sauvegardes et restaurations restent liées à l'instance et à son registre de suppression. Le déploiement multi-MSP dans un même runtime est hors du cadrage retenu.

## 2. Contrats et invariants au-delà de JSON Schema

| Contrat | Responsabilité | Validation applicative indispensable |
|---|---|---|
| `CompanyIdentity` | Identité, alias et résolution | Rapprochement stable, homonymes et autorisations ; pas de jointure globale par nom |
| `SourceDocument` | Origine, lecture, version, empreinte, usage et accès | Source autorisée, URI sécurisée, conservation et conformité au périmètre |
| `EvidenceSpan` | Citation, offsets et document/version | Passage réellement présent ; bornes, entreprise, date et droits corrects ; mapping des pages PDF à préciser |
| `Observation` | Valeur typée, unité, statut, validité et preuves | Support exact, unité autorisée pour le champ, contradictions ; `unknown` implique valeur `null` et motif |
| `CommercialSignal` | Événement et observations | Catégorie non positive par défaut ; pas de budget déduit d'un financement |
| `Need` | Taxonomie et statut métier | Confirmation par déclaration client autorisée ou exigence fiable explicite ; prouver le lien et la date, pas seulement remplir un ID |
| `OfferVersion` | Catalogue et règles applicables | Service existant, version autorisée, prérequis/exclusions/disponibilité |
| `InstalledService` | Parc déclaré/vérifié et temporalité | Contrat/source appropriés ; nom suggéré ≠ installation ; filtre de provenance central |
| `Opportunity` | Stade et qualification | Transitions versionnées ; signature et horizon documentés ; valeur/devise compatibles |
| `Score` | Indice, couverture et bornes | Calcul déterministe, poids/grilles versionnés, inconnues, cohérence arithmétique et veto ; aucun score assimilé à probabilité |
| `DossierSnapshot` | Projection versionnée | Atomicité, monotonie, références du même compte et droits de lecture |
| `DecisionRecord` | Besoin → offre → action | Relations réelles, preuve/contre-preuve, politique courante, dates ; proposition externe seulement après besoin confirmé, éligibilité et approbation humaine valide |
| `CommercialEvent` | Journal de faits commerciaux | ID idempotent par source/périmètre, acteur/canal attribués, compensation ; événement client distinct d'une consultation KAM |
| `AIRun` | Traçabilité d'une exécution | Références minimales, secrets exclus, coûts inconnus `null`, état dégradé explicite ; pas de raisonnement interne stocké |
| `EmbeddingRecord` | Traçabilité index/modèle/chunk | Dimension effective et espace cohérents, vecteur non nul si normalisé, ACL avant/après retrieval, tombstones et invalidation |

Les listes de références ont des bornes dans le draft pour protéger les entrées ; elles ne définissent pas le nombre de documents d'un portefeuille. Les références du dossier pourront être paginées ou projetées selon les volumes mesurés. Les valeurs quantitatives complexes et tableaux restent à préciser avec unités et schémas dédiés ; ne pas les convertir en texte libre pour contourner le contrat.

Le schéma limite `conversion_probability` à `null`. Il vérifie certaines conditions locales, mais ne peut vérifier ni la vérité d'un passage, ni la propriété d'une preuve, ni l'accord humain dans une autre table. Les validations inter-entités sont obligatoires avant persistance ET restitution.

## 3. Mapping des états existants

| Existant | Adaptation cible proposée | Condition |
|---|---|---|
| `SourceObservation.COLLECTED` | `candidate` | Collectée ne signifie pas étayée |
| `SourceObservation.VERIFIED` | Historique de revue conservé | Promouvoir vers `supported` seulement si document/passage/attribution contrôlés |
| `SourceObservation.REJECTED` | Rejet historique distinct d'une contradiction | Conserver motif ; ne pas confondre non pertinent et faux |
| `Evidence.FACT` + `CONFIRMED` | Fait revu historiquement | Vérifier chaîne de preuve avant statut documentaire V2 |
| `Evidence.HYPOTHESIS` | Hypothèse | Ne pas promouvoir automatiquement à besoin confirmé |
| `Fact.reported/inferred/confirmed` | Statuts hérités via adaptateur | Conserver méthode, auteur et provenance ; mapping explicite par parcours |
| Résultat Research `supported/corroborated` | Candidat à observation étayée | Validation contrat/références + identité + passage + temporalité et permissions |
| `SectorOfferEvent.VIEWED` | Événement d'engagement attribué | Vérifier acteur et canal ; consultation KAM ≠ client |

Un backfill conserve original, version du mapping et justification. Si la preuve manque, inscrire la limite au lieu d'effacer ou d'inventer la provenance.

## 4. Matrice d'accès à faire approuver

| Principal | Existant observé | Règle V2 proposée / cas de refus |
|---|---|---|
| Anonyme | Santé/catalogue/outils et transcription déclarés publics | Limiter aux contenus explicitement publics ; transcription et opérations coûteuses selon parcours autorisé à définir |
| Client B2B | Parcours conversationnel ; rapprochement de certains événements par nom/email | Session et entreprise explicitement liées ; aucun accès par nom/email seul à des dossiers d'autrui |
| KAM | Comptes affectés directement ou via portefeuille actif | Même périmètre dans documents, preuves, jobs, décisions, exports et caches ; refus des comptes d'un autre KAM |
| Commercial terrain | Affectation commerciale/portefeuille | Même contrôle sur son périmètre, sans privilège KAM implicite |
| KAM_MANAGER | Comptes `KAM_OFFICE` | Limiter à l'instance/MSP autorisé ; revue des dossiers de son entité |
| SUPERVISOR | Comptes `BACK_OFFICE` | Limiter à son entité et son périmètre ; aucun accès global indirect via analytics |
| ADMIN / superuser | Tous comptes de l'instance ; réindexation administrative | Privilège explicite et audité au sein de l'instance ; aucun accès automatique à une autre instance MSP |
| Worker Core | Travaille sur jobs persistants et propriétaires | Revalider périmètre/autorisation lors d'application et restitution ; aucun compte choisi par le modèle |
| Identité Analysis | `Workspace`, `ClientIdentity`, permissions et propriété du job | Correspondance explicite avec le scope Core ; jetons serveur hors prompts et clients UI |

Cas de test obligatoires : accès inter-KAM, rôle révoqué entre job et application, changement d'affectation, cache après révocation, ID de preuve d'un autre compte, export par ID direct, résultat de retrieval caché non autorisé, job appartenant à un autre utilisateur, recherche par homonyme, agrégat d'une petite cohorte.

Les ACL doivent s'appliquer avant collecte/retrieval et après réassemblage. La décision de rendre un catalogue public ne rend pas publiques les observations de comptes qui citent ce catalogue.

## 5. Conservation, consentement et décisions de gel

À faire valider : propriétaire de données, finalité par type, consentement/autorisation de transcription, accès au brut audio/document, durées, purge des index et caches, sort des références après suppression, partage fournisseur et régions autorisées, agrégation minimale et droits d'opposition. Les traces doivent conserver les références nécessaires avec masquage, sans recopier tout le contexte brut.

L'assistant est désigné par l'utilisateur pour préparer et valider les choix techniques, métier et d'exploitation sur les preuves disponibles. Le périmètre mono-MSP par instance est validé explicitement ; les durées de conservation, fournisseurs, poids et mappings ne sont pas approuvés par cette seule décision. Une revue unique ne constitue pas deux annotations indépendantes. Consigner les versions acceptées et les preuves de validation avant de brancher les schémas au runtime.
