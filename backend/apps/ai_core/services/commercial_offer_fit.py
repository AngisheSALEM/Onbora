"""Catalogue-backed leads to discuss, inferred from public activity context."""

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
        ("hotellerie", "hebergement touristique", "hotel", "restaurant"),
        "internet_fibre_illimite",
        "Un accès fixe peut soutenir la gestion des réservations, les paiements et les usages Web de l’établissement.",
        "Quels usages dépendent de la connexion et la fibre est-elle disponible à l’adresse du site ?",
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


def suggest_commercial_offers(*context):
    normalized = unicodedata.normalize("NFKD", " ".join(value or "" for value in context).casefold())
    evidence = "".join(char for char in normalized if not unicodedata.combining(char))
    matches = {}
    for terms, service_id, reason, question in OFFER_FIT:
        if any(term in evidence for term in terms):
            matches.setdefault(service_id, (reason, question))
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
