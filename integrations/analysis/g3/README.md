# Extension Analysis pour ingestion G3

Patch Git basé sur `8bf89d2`, commit local `c08a14d`. Appliquer dans un checkout propre Analysis avec `git am <chemin-du-patch>`, puis exécuter ses tests avant déploiement. Le contrat 2.0 reste inchangé ; `docs/schema-acquisition-v1.json` correspond au schéma Core `research-acquisition.v1.schema.json`.

Le patch expose uniquement les documents conservés d’un job autorisé. Le Core doit activer `ONBORA_RESEARCH_ACQUISITION_ENABLED=True` après disponibilité de cette route. Aucun serveur fournisseur n’a été modifié par la préparation du patch.
