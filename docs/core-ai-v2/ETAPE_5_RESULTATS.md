# Étape 5 — qualification et décision déterministe

Livraison locale du 28 décembre 2026. Les résultats de l’étape 4 sont admis dans l’historique avec l’accord de l’utilisateur. Aucune étape 6 ni bascule des écrans Web/mobile n’est engagée.

## Résultat livré

Le service `services/commercial_decision.py` fournit une décision canonique par snapshot de compte, politique `commercial.g5.v1` et empreinte du catalogue. Les adaptateurs `domain.recommendation.recommend_account_services` et `lead_offer_analysis.analyze_account_offers` lisent ce même résultat ; les appels répétés conservent le même identifiant. Les interfaces conversationnelles V1 restent des suggestions de compatibilité : leur raccordement aux rendus communs appartient à l’étape 6. Aucun rapprochement implicite entre identifiants de catalogue V1 et IDs de service G2 n’est ajouté.

Avant tout score d’adéquation, les règles contrôlent taxonomie, besoin confirmé, disponibilité, période de validité catalogue, zone déclarée, prérequis, exclusions, parc et statut contractuel. Une règle catalogue absente/invalide ou une preuve de parc manquante donne une inconnue explicite. Un alias exact administré retrouve le service installé et empêche une nouvelle acquisition par simple différence de nom. Les branches acquisition, extension, renouvellement et rétention nécessitent des faits structurés : aucun renouvellement ou incident n’est présumé.

Il existe un seul OfferFit par offre/version dans la décision ; toutes les évaluations de besoins restent accessibles pour expliquer le choix. Un besoin hypothétique peut avoir un score observé élevé sur les dimensions connues tout en restant non éligible à une proposition. Les motifs, inconnues, preuves et contre-preuves sont conservés. Les contradictions critiques suspendent la progression.

## Politique et étapes

- Besoins : transitions explicites entre inconnu, hypothèse, déclaré, confirmé, contredit et obsolète. Le stockage G2 conserve `rejected` pour contredit et la fin de validité pour obsolète, sans modification du contrat dossier.v2.1 gelé. La confirmation exige toujours un passage client et un acteur humain ; une recommandation ou un secteur ne confirme rien.
- Convention des scores : `C=sum(w*m)`, `L=100*sum(w*m*x)`, `U=L+100*(1-C)`, `S_obs=L/C` si C>0 sinon null. Poids positifs de somme 1, dimensions explicites, valeurs bornées, calcul Decimal et arrondi quatre décimales. Le veto est séparé du score.
- Grilles initiales : OfferFit besoin 0,4, disponibilité/zone/prérequis 0,2 chacun ; BANT quatre poids 0,25 ; MEDDPICC huit poids 0,125 ; priorité lead besoin 0,4 et budget/autorité/calendrier 0,2 chacun. La qualité documentaire porte uniquement sur présence de passages exacts et fraîcheur ; elle ne certifie pas la vérité sémantique. Signal commercial et risque restent des indices distincts non évalués par ce nouveau service, sans conversion d’un score lexical ou BANT en risque/probabilité.
- Cycle : MQL exige une offre éligible et un besoin confirmé ; SAL ajoute une acceptation commerciale humaine ; SQL exige les quatre dimensions BANT confirmées ; opportunité ajoute une ouverture humaine documentée. Les états attente, blocage et disqualification sont distincts du stade. Gagné exige une signature attestée et une date valable ; perdu exige un motif humain. Aucun score ne ferme une vente.
- Une préparation de proposition exige un dossier/catalogue encore courants, SQL ou opportunité, aucune contradiction critique et un accord humain lié à cette décision. Seules les versions d’offres éligibles figurent dans `authorized_offer_version_ids`. Le stade effectif PROPOSAL dépend de cet accord. Aucun envoi ou acte externe n’est autorisé par ce service.

Ces grilles constituent une politique initiale d’ingénierie retenue dans la délégation de cadrage. Elles ne sont ni statistiquement calibrées ni présentées comme validées par le corpus indépendant. Les observations humaines structurées sont traitées comme des attestations de revue ; la validation sémantique exhaustive des citations et l’orchestration multirendu restent à l’étape 6.

## Finance, versions et accès

Les montants par offre exigent un devis humain étayé lié à sa version exacte : prix unitaire, quantité entière positive, devise connue et récurrence mensuelle. Sans quantité ou période compatible, MRR et marge restent à `null` ; sans coût, la marge reste à `null` même si le MRR est calculable. Aucun taux de change, coût ou montant issu du CA n’est inventé. Les montants sont calculés en Decimal avec arrondi monétaire explicite. Les prix de deux versions d’offre ne sont pas mélangés.

Les décisions sont empreintées, expirent au plus tard avec leurs preuves/catalogue ou 24 h après le snapshot, et revalident le scope à chaque lecture. Un changement de dossier ou de catalogue invalide l’autorisation de préparation ; un retrait de source ferme les snapshots historiques et neutralise aussi le payload des décisions G5. Les validations humaines sont idempotentes et journalisées dans CommercialEvent. Une décision expirée demande une actualisation du dossier/des sources, pas une prolongation silencieuse de l’accord.

Routes additives authentifiées : `POST dossiers/<id>/qualification/`, `GET qualification-decisions/<uuid>/`, `POST qualification-decisions/<uuid>/approve/`, sous `/api/ai/` et `/api/v1/ai/`. Les validations commerciales exigent KAM, manager KAM ou administration, dans le périmètre visible. Les IDs et versions viennent de l’application. Les contrats `commercial-offer-rules.g5.v1` et `commercial-decision.g5.v1` sont exportés depuis les types exécutables ; l’enveloppe de lecture ajoute les droits courants et la validation humaine au payload persisté.

## Vérifications et limites

[Essai sur copie](commercial-g5-copy.json) : 1 341 comptes, 1 341 décisions, second passage sans doublon. Tous restent LEAD et aucune offre n’est éligible dans cette population conservée : l’absence de besoins confirmés et de règles catalogue étayées n’est pas remplacée par des valeurs positives. Ce résultat n’est pas un taux de précision commerciale.

[Migration/restauration](recovery-g5.json) : migration additive 0012 sur copies, retour aux migrations initiales puis seconde application, graphes cohérents et modèles sans dérive ; fichiers sources et registre Analysis inchangés. Appliquer cette migration avant de charger le nouveau code dans une instance active. Aucune migration de la base active n’est effectuée dans ce lot.

Les tests couvrent couverture 0/1 et partielle, poids/valeurs invalides et non finis, bornes, arrondis, veto, finance sans quantité/coût, hypothèse à score observé 100, offre incompatible, zone inconnue, alias installé, absence de besoin, réutilisation de décision, validation idempotente, offre inéligible exclue de la préparation, changement de catalogue/dossier et corruption du payload. Les compteurs finaux figurent dans `unit_tests_plan.md`.

L’interface et les anciennes suggestions ne basculent pas automatiquement : l’étape 6 doit brancher les rendus sur les adaptateurs de compte canoniques, puis vérifier leur cohérence. Les règles des offres réelles restent à renseigner et revoir dans des versions immuables ; les versions legacy sans ces règles demeurent inconnues. Les réserves G0 sur double annotation indépendante et exploitation réelle restent ouvertes.

Les nouveaux résultats attendent leur admission explicite dans l’historique.
