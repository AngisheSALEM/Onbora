# Étape 9 — outillage livré, bascule non validée

Travaux du 29 décembre 2026, base `c223719`. Les résultats de l’étape 8 sont admis dans l’historique à la demande de l’utilisateur. Celui-ci remplace le choix AWS intermédiaire par Render et demande un accompagnement LOW. L’assistant prépare les validations déléguées ; il ne remplace pas deux annotateurs indépendants ou un pilote utilisateur réel.

**Statut : préparation technique locale terminée ; G9 reste bloqué. Aucun déploiement Render ni bascule de production n’est attesté.** L’étape 10 n’est pas engagée et aucune probabilité n’est publiée.

## Contrôle du déploiement

`CoreRollout` porte un état par instance : `off`, `shadow`, `pilot`, `general`, génération, version, cohorte et permissions distinctes d’acquisition/échange. Les transitions sont réservées à l’administration, atomiques, contrôlées par génération et journalisées. Le journal est immuable par les commandes/modèles de l’application. Un arrêt ne dépend pas de la validité d’une ancienne preuve et ne supprime aucune donnée.

Hors environnement local, les surfaces contrôlées sont fermées sans état approuvé, flag global, version correspondante, transport strict et preuve valide. Une nouvelle version, une preuve expirée, une autre instance/environnement/cohorte ou un contrôle de qualité bloquant ferme la lecture. Le mode local sans configuration conserve les parcours de développement G8 ; il ne constitue pas un pilote approuvé.

Le contrat `release.g9.v1` conserve effectifs, vrais/faux positifs, faux négatifs, support des assertions, assertions critiques, anomalies d’accès, tests, mesures, revues et références. La précision, le rappel et leurs intervalles de Wilson à 95 % sont calculés. Une absence de dénominateur, un nombre non fini, un total incohérent, une seule identité de relecture ou une preuve périmée ne devient pas un succès. Les références et identités déclarées restent à examiner par l’opérateur ; cet outillage ne certifie pas à lui seul l’indépendance des personnes.

Politique initiale : précision/support ≥95 %, aucune fuite/affirmation interdite/assertion critique non soutenue, preuves de restauration/retrait/rollback, au moins trente mesures par parcours et budgets p95 du plan. Validité maximale d’une preuve : sept jours. Le passage général nécessite un pilote observé au moins 24 h et une revue KAM distincte de l’opérateur. Aucun de ces jalons métier n’est déclaré atteint sur la base des fixtures.

## Périmètre, effets et surveillance

Les surfaces dédiées de restitution G6/PDF et d’intelligence G8 utilisent un contexte de cohorte par requête, intersecté avec les droits existants. Le contexte est rétabli après réponse ou erreur. Les listes, pairs, agrégats, reprises et comptes rendus de ces surfaces ne peuvent lire un compte hors pilote. Les anciens contrats V1 ne sont pas supprimés ni tous reroutés automatiquement par ce lot.

Un pilote de lecture n’autorise pas une collecte ou un échange. Les files de recherche, la planification de veille et l’outbox relisent les permissions avant de démarrer ; les comptes hors cohorte ne sont pas pris. Un arrêt concurrent remet une recherche en attente ou reporte l’échange, sans inventer un succès. Une opération distante déjà émise ne peut pas être annulée par un flag ; son reçu reste à rapprocher. La livraison CRM conserve les contrôles de cible/version/source et l’ID stable G7.

`CoreSurfaceMetric` ne stocke que l’instance/version, la génération, la surface, le code HTTP et la latence, sans requête, token, réponse ou citation. La commande de surveillance publie effectifs, p95, erreurs, retards et files d’échec ; pas de latence positive fabriquée sans échantillon. Les 503 d’un arrêt sont observés comme une indisponibilité et doivent être identifiés comme tels par l’opérateur. Aucun service d’alerte externe n’a été configuré.

Le formulaire d’avis du suivi capture compte autorisé, utilité, temps de préparation facultatif, décision et motif de correction/rejet. Ce sont des soumissions KAM, pas une mesure automatique d’exactitude. Aucune revue n’a été créée artificiellement dans la base active.

## Préparation Render

Le fichier historique de déploiement ne lance plus `seed_all`, migrations ou workers pendant la construction. Les autodeploys de code sont désactivés. Un modèle de production séparé est fourni : [configuration](../../deploy/render-production.yaml), [procédure](RENDER_G9_RUNBOOK.md). Il propose des ressources payantes à examiner avant approbation, sans créer de base ni transmettre de secret.

La première mise en service est fermée en bootstrap : réponse constante de maintenance, aucune base, route métier, lecture de fichier ou exécution de worker. Elle permet de préparer le disque et les données avant le contrôle de démarrage. Ensuite le runtime vérifie migrations, sécurité, PostgreSQL, identité/version, transport strict, montage du registre et emplacement durable des médias. Les workers sont explicites et partagent le volume du backend ; les anciennes boucles ne sont plus démarrées automatiquement.

Les deux YAML sont validés par le schéma officiel Render, [preuve](render-g9-validation.json). Cette validation de structure n’est ni un build distant réussi ni une vérification de capacité ou de coût. Au dernier appel d’inventaire, Render répond que la connexion n’est pas authentifiée ; aucun espace, service, déploiement ou secret distant n’a pu être inspecté. Aucune ressource n’a été créée. AWS n’a pas été modifié après le changement de cible.

## Vérifications exécutées

| Vérification | Résultat | Portée |
|---|---|---|
| Régression backend | 1 623 tests réussis, dont 31 tests de déploiement et 4 de démarrage | Bases isolées, réseau externe bloqué |
| Web | TypeScript, lint ciblé, build réussis | Écran de suivi et avis KAM ; pas de parcours connecté Render |
| Mobile | 25 tests réussis | Régression des parcours KAM existants |
| Contrats et hooks | G2/G5/G6/G7/G9, contrôles structurels, architecture et design validés | Sources locales |
| Restauration | 0017 appliquée/inversée/réappliquée ; cinq nouvelles tables | Copies SQLite, données historiques conservées |
| Analysis | Restauration en 79,926 s avec budget de 180 s, retraits rejoués sans résurrection | Copie fermée, pas de serveur de production |
| Application locale | Sauvegarde privée vérifiée, migration appliquée sans dérive ni migration en attente | Aucun pilote ou feedback fabriqué, aucun worker lancé |

La [copie de portefeuille](rollout-g9-copy.json) matérialise 1 341 dossiers/index deux fois sans doublon. Les empreintes des tables métier historiques sont conservées. La comparaison produit 1 008 cas où V1 présente un score non confirmé par la couverture canonique et 333 sans divergence de classification. Ces 1 008 cas requièrent une revue ; ils ne sont pas autant de faux positifs prouvés. Le rejeu ne crée pas d’évaluation en double et ne déclenche ni modèle, collecte, événement commercial ou échange.

Sur cette copie, un pilote sans preuve est refusé, puis `off` bloque nouvelles lectures V2 et nouveaux effets ; les sources historiques sont conservées. Trente lectures de dossier et trente restitutions HTTP déterministes sont chronométrées. Les valeurs exactes sont dans le rapport ; elles ne représentent pas le réseau Render, une conversation fournisseur, le portefeuille complet sous charge ou un SLO de production validé.

Un contrôle préliminaire a été interrompu lors d’une variation des octets du fichier actif, sans attribution certaine de sa cause. L’exercice retenu vérifie explicitement le mode lecture seule, les octets **et les empreintes logiques des tables applicatives**, ainsi que le registre indépendant. Les sources et le registre sont inchangés dans ce résultat final. Les essais préliminaires et journaux restent privés, sans contenu métier dans le rapport public.

Preuves complémentaires : [restauration](recovery-g9.json), [application locale](local-g9-verification.json), [contrat d’évidence](release.g9.v1.schema.json). Les données et sauvegardes de travail restent sous les répertoires privés ignorés par Git.

## Conditions restantes pour franchir G9

- Terminer la connexion Render et vérifier le service, la version effective, les variables, le PostgreSQL, les fichiers, les médias et le registre réellement déployés ; examiner/approuver les ressources avant création.
- Restaurer et rapprocher les données du véritable hébergement source, organiser les écritures concurrentes et les essais connectés. Les copies locales ne prouvent pas la reprise du PostgreSQL ou du stockage distant.
- Annoter/arbitrer le corpus indépendant de 180 cas, établir les métriques de précision/support et les preuves réelles de sécurité et d’exploitation liées à la version/cohorte.
- Exécuter le pilote KAM, sa revue et les mesures de charge, fournisseur, coût et latence sur la cible ; éprouver le retour arrière de cette cible avant généralisation.

Ces conditions proviennent du plan accepté, sections G0/G9. Elles ne sont pas levées par la délégation à l’assistant ou par des tests automatisés. Le lot technique peut être admis dans l’historique ; la bascule de production demeure bloquée.
