"""Catalogue-backed leads to discuss, inferred from public activity context."""

import re
import unicodedata
from functools import lru_cache

from apps.ai_core.catalog import load_catalog
from .sector_rules_compiler import DEFAULT_CATALOG_PATH


# Each rule ties an observable activity or signal to a question for the KAM.
OFFER_FIT = (
    (
        ("milieu rural", "zones rurales", "soins de sante primaires"),
        "airbox_4g",
        "Pour une équipe qui intervient hors du siège, un accès mobile peut aider à transmettre ses rapports et à joindre la coordination.",
        "Sur quels sites les équipes manquent-elles de connexion, et quelle couverture 4G y est disponible ?",
    ),
    (
        ("soins de sante primaires", "systemes de sante", "rapports d’activite", "collaboration"),
        "microsoft_365",
        "Des équipes qui collectent et consolident des rapports peuvent partager leurs documents de travail et suivre les mises à jour au même endroit.",
        "Comment les rapports non cliniques sont-ils partagés aujourd’hui, et combien de personnes y contribuent ?",
    ),
    (
        ("sante, agriculture et education", "programmes multisectoriels"),
        "microsoft_365",
        "Des équipes qui gèrent des programmes dans plusieurs domaines peuvent utiliser un espace commun pour centraliser les rapports et suivre les dossiers entre programmes.",
        "Les équipes santé, agriculture et éducation travaillent-elles avec des fichiers séparés ou un espace partagé ?",
    ),
    (
        ("interconnexion", "multi-sites", "multisite", "nouvelles implantations", "plusieurs sites"),
        "liaison_specialisee_vpn",
        "Un réseau privé peut relier les sites qui doivent accéder aux mêmes outils de gestion depuis plusieurs implantations.",
        "Quels sites doivent échanger, et quelles applications nécessitent un accès commun ?",
    ),
    (
        ("hotellerie", "hebergement touristique", "hotel", "restaurant", "catering", "tourisme", "horeca"),
        "internet_fibre_illimite",
        "Un accès fixe peut soutenir la gestion des réservations, les paiements et les usages Web de l’établissement.",
        "Quels usages dépendent de la connexion et la fibre est-elle disponible à l’adresse du site ?",
    ),
    (
        ("transport routier", "transport de marchandises", "transport et logistique", "transport public",
         "flotte de vehicules", "livraison", "fret routier"),
        "essentiel_m2m",
        "Si l’entreprise exploite des véhicules ou équipements connectés, des SIM M2M peuvent transmettre leur position et leur état à un outil de suivi.",
        "Avez-vous des véhicules ou équipements à suivre et un logiciel capable de recevoir leurs données ?",
    ),
    (
        ("exploitation miniere", "mines et carrieres", "activites minieres", "exploitation mines", "mines et cuivre", "exploitation de carriere", "chantier minier", "extraction miniere", "travaux miniers", "carriere de gres"),
        "airbox_4g",
        "Un accès mobile partagé peut aider à connecter les équipes sur un chantier temporaire couvert en 4G.",
        "Quels chantiers temporaires doivent remonter des documents et quelle couverture y est disponible ?",
    ),
    (
        ("ecole", "education", "universite", "formation professionnelle", "enseignement",
         "aide humanitaire", "aide sociale", "developpement communautaire", "conservation de la nature", "droits humains", "formation et autonomisation", "conseil formation", "protection communautaire"),
        "microsoft_365",
        "Un espace de travail partagé peut faciliter la coordination des équipes et le partage des documents de programme.",
        "Quels supports de formation ou documents de projet sont partagés aujourd’hui et avec combien de personnes ?",
    ),
    (
        ("clinique", "hopital", "laboratoire medical", "centre medical", "sante medecine", "sante medicale", "pharmacie", "pharmaceutiques", "pharmaceutique", "banque", "assurances", "microfinance", "fintech"),
        "cyber_diagnostic",
        "Si des applications métier ou des comptes sensibles sont en jeu, un diagnostic aide à prioriser les protections après un état des lieux.",
        "Quels accès et applications métier sont les plus sensibles, et quand ont-ils été évalués pour la dernière fois ?",
    ),
    (
        ("commerce de detail", "vente au detail", "distribution", "supermarche", "boutique", "grossiste", "ventes en ligne", "pieces de rechange", "quincaillerie", "marketplace locale"),
        "api_orange_money",
        "Si l’entreprise veut encaisser des paiements à distance, cette intégration peut relier le paiement mobile à son parcours de commande.",
        "Les clients paient-ils déjà à distance et votre application ou site peut-il intégrer un moyen de paiement ?",
    ),
    (
        ("aide d’urgence", "aide d'urgence", "sur le terrain", "etudes de terrain", "intervention d'urgence", "sites temporaires"),
        "airbox_4g",
        "Un routeur mobile peut fournir une connexion partagée aux intervenants sur les sites temporaires couverts en 4G.",
        "Quelles équipes ont besoin d’un accès partagé sur le terrain et où interviennent-elles ?",
    ),
    (
        ("agence en douane", "agent maritime", "transitaire", "transport aerien", "transport maritime",
         "transports et logistiques", "transport et entreposage", "terminaux portuaires", "import export"),
        "internet_fibre_illimite",
        "Si les opérations dépendent d’un accès continu aux outils de réservation ou d’échange de documents, un accès fixe peut soutenir ces usages au bureau.",
        "Quels échanges numériques bloqueraient votre activité en cas de coupure et la fibre couvre-t-elle le bureau concerné ?",
    ),
    (
        ("energie solaire", "mini reseaux", "energie hydroelectrique", "centrale solaire",
         "equipements industriels", "unite industrielle", "fabrication pharmaceutique"),
        "essentiel_m2m",
        "Si les installations doivent être suivies à distance, des SIM M2M peuvent transmettre des mesures vers un outil de supervision.",
        "Quels équipements faut-il superviser à distance et disposent-ils déjà d’un module de transmission ?",
    ),
    (
        ("construction", "travaux publics", "genie civil"),
        "airbox_4g",
        "Un routeur mobile peut équiper un bureau de chantier couvert en 4G pour envoyer les comptes rendus et documents de suivi.",
        "Sur quels chantiers avez-vous besoin d’un accès partagé et la couverture mobile y est-elle suffisante ?",
    ),
    (
        ("cyberattaque", "ransomware", "surveillance de securite"),
        "micro_soc",
        "Une surveillance des événements de sécurité peut aider l’équipe à détecter plus tôt les incidents et à organiser leur traitement.",
        "Quels postes et services doivent être surveillés et qui traite les alertes aujourd’hui ?",
    ),
)


@lru_cache(maxsize=1)
def published_offers():
    return {
        entry.service_id: entry for entry in load_catalog(DEFAULT_CATALOG_PATH).services
        if entry.portfolio_scope == "rdc" and entry.rdc_availability == "published_local"
    }


def normalized_context(value):
    normalized = unicodedata.normalize("NFKD", value.casefold().replace("’", "'"))
    plain = "".join(char for char in normalized if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", plain))


def matched_activity_offers(text):
    evidence = f" {normalized_context(text)} "
    matches = {}
    for terms, service_id, reason, question in OFFER_FIT:
        if any(f" {normalized_context(term)} " in evidence for term in terms):
            matches.setdefault(service_id, (reason, question))
    return matches


def suggest_commercial_offers(*context):
    matches = matched_activity_offers(" ".join(value or "" for value in context))
    if not matches:
        return []

    offerings = published_offers()
    return [
        {
            "name": offerings[service_id].name,
            "source_url": offerings[service_id].source_url,
            "reason": reason,
            "question": question,
        }
        for service_id, (reason, question) in matches.items() if service_id in offerings
    ][:3]
