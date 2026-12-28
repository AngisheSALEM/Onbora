# Décision d'entrée dans le lot P0 — 28 décembre 2026

Autorité : demande explicite de l'utilisateur de réaliser l'étape 1 ; responsabilité technique, métier et exploitation confiée à l'assistant. Cette décision couvre le travail local réversible et les correctifs de confiance ; elle ne vaut pas validation de production ni levée artificielle de G0.

## Périmètre et contrats du lot

Un seul MSP par instance. Pas de nouveau routeur multi-MSP, de champ tenant sélectionné par le client ou de changement d'hébergement. Les affectations individuelles, portefeuilles actifs et rôles définissent les comptes accessibles au sein de l'instance. Les recherches par nom ne choisissent jamais entre deux homonymes autorisés.

| Contrat P0 retenu | Invariant et compatibilité |
|---|---|
| Priorité commerciale | Score entier ou `null`, catégorie `UNQUALIFIED` si aucun facteur déclaré ; politique `priority.p0.v1`. Ce score de règles n'est pas une probabilité. |
| Conversion | `conversion_probability=null`, y compris pour les anciennes valeurs catégorielles ; aucun modèle calibré autorisé. Prévision post-visite également neutralisée. |
| Finance | MRR estimé, revenu à risque et potentiel d'upsell restent `null` faute de preuve ; chiffre d'affaires et budget ne sont jamais convertis en revenu MSP. Les montants installés saisis restent des données distinctes. |
| Admission | Comptes explicitement marqués exclus des projections ; offres marquées exclues du parc. Une absence de marqueur ne certifie pas la provenance. |
| Santé | `UNKNOWN` et scores `null` si aucun fait disponible ; pas de snapshot numérique fabriqué. Politique `risk.p0.v1` invalide les caches antérieurs. |
| Signal | État initial `UNKNOWN`, 0, `WEAK` ; aucune promotion forte par le rédacteur LLM. Politique `signal.p0.v1` et archivage des anciennes valeurs pour retour contrôlé. |
| Dossier préparatoire | `dossier_revision` est une empreinte de contenu, `revision_scheme=content-sha256.v1`, pas encore une version monotone de dossier canonique. |
| Exécution | UUID serveur de corrélation, statut/erreur bornés, modèle, durée ; aucun prompt, audio ou corps fournisseur dans les nouvelles traces. |
| Événement | Validation humaine liée à l'acteur et à la version de session, clé unique et écriture atomique. Ce journal minimal n'est pas encore l'historique CRM complet. |
| Research V2 | Contrat serveur-à-serveur existant conservé ; diagnostics locaux additifs, identité et preuves toujours contrôlées. |

Les clés JSON existantes sont conservées. Les types deviennent volontairement plus stricts : consommateurs Web adaptés, rendu mobile générique compatible vérifié avec des valeurs nulles. Les anciens caches de score/risque sont invalidés à la lecture par version ; les signaux historiques sont neutralisés par une migration séparée. Aucune suppression de source historique.

Les 15 schémas V2 restent des propositions pour le futur dossier/preuves. Leur gel exhaustif, les liens inter-entités, la durée de conservation et la correspondance effective des identités Analysis ne sont pas prétendus achevés. Cette décision fige uniquement les invariants P0 ci-dessus.

## Dépendances et exploitation

Le dépôt Analysis est accessible à la révision `8bf89d2`. Sa base privée et ses commandes de restauration ont été vérifiées sur copies ; son environnement virtuel d'origine est inutilisable localement et aucun serveur local n'est joignable. Les appels fournisseur réels, la collecte en fonctionnement et les identités de déploiement ne sont donc pas validés.

Les tests utilisent des bases dédiées et bloquent les connexions externes ; les migrations utilisent des copies isolées. Aucun schéma de base applicative active n'est modifié. Le rapport de restauration confirme l'intégrité des sources. Aucun coût cloud, modèle, quota ou seuil de performance n'est annoncé sans mesure.

## Réserves maintenues

- G0 : finaliser contrats dossier/preuves, politique de conservation/suppression, correspondance Analysis et configuration effective de production.
- Évaluation : 24 cas de contrat préparés, corpus de 150–300 décisions à double annotation indépendante non constitué. Les tests ne mesurent pas la précision commerciale.
- Déploiement : lancement/versions workers, stockage, quotas/coûts, sauvegarde et reprise sur infrastructure réelle à vérifier avant bascule.

Le lot P0 est livré avec ces réserves explicites ; le jalon global G0 reste ouvert. L'étape 2 n'est pas commencée dans ce lot. La suppression d'un défaut P0 ne dépend pas de la disponibilité d'un benchmark de retrieval futur.
