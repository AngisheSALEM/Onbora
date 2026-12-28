"""Repérage, en lecture seule, des fiches fabriquées par l'ancienne recherche.

Jusqu'en décembre 2026, une recherche sans résultat créait une fiche au nom de la
saisie, avec un site, un secteur, un effectif et une ville inventés. Ces valeurs
forment une signature reconnaissable. Rien ici ne modifie ni ne supprime de fiche.
"""
from collections import defaultdict
from dataclasses import dataclass, field

from django.db.models import Count, Q

from sales.models import Enterprise

FULL_SIGNATURE = "SIGNATURE_COMPLETE"
PARTIAL_SIGNATURE = "SIGNATURE_PARTIELLE"
SIMULATED_KAABU = "KAABU_SIMULE"

# Triplets (secteur, effectif, ville) que l'ancienne recherche attribuait.
GENERATED_PROFILES = frozenset({
    ("Services aux entreprises", "20-99 employés", "Paris"),
    ("Médical / Santé", "20-99 employés", "Lyon"),
    ("Technologie / Numérique", "100-499 employés", "Paris"),
    ("Commerce / Retail", "2-19 employés", "Paris"),
})

# Entreprises d'exemple renvoyées par KaabuClient hors connexion.
SIMULATED_KAABU_IDS = ("KB-345678901", "KB-456789012")


@dataclass
class SuspectEnterprise:
    enterprise: Enterprise
    reason: str
    linked_records: dict = field(default_factory=dict)


def _classify(enterprise):
    if enterprise.kaabu_organization_id in SIMULATED_KAABU_IDS:
        return SIMULATED_KAABU
    # Une référence CRM prouve une autre origine que l'ancienne recherche.
    if enterprise.crm_id or enterprise.crm_record_id or enterprise.kaabu_organization_id:
        return None

    generated_website = f"https://{enterprise.name.lower().replace(' ', '')}.cd"
    website_matches = enterprise.website == generated_website
    profile_matches = (
        enterprise.sector, enterprise.approximate_size, enterprise.location
    ) in GENERATED_PROFILES
    if website_matches and profile_matches:
        return FULL_SIGNATURE
    if website_matches or profile_matches:
        return PARTIAL_SIGNATURE
    return None


def _count_linked_records(enterprise_ids):
    counts = defaultdict(dict)
    for relation in Enterprise._meta.related_objects:
        lookup = relation.field.name
        rows = (
            relation.related_model._base_manager
            .filter(**{f"{lookup}__in": enterprise_ids})
            .order_by()
            .values_list(lookup)
            .annotate(total=Count("pk"))
        )
        label = relation.related_model.__name__
        for enterprise_id, total in rows:
            counts[enterprise_id][label] = counts[enterprise_id].get(label, 0) + total
    return counts


def find_search_generated_enterprises():
    candidates = Enterprise.objects.filter(
        Q(kaabu_organization_id__in=SIMULATED_KAABU_IDS)
        | Q(website__startswith="https://", website__endswith=".cd")
        | Q(location__in={location for _, _, location in GENERATED_PROFILES})
    ).order_by("created_at", "pk")
    suspects = [
        SuspectEnterprise(enterprise, reason)
        for enterprise in candidates
        if (reason := _classify(enterprise))
    ]
    linked = _count_linked_records([suspect.enterprise.pk for suspect in suspects])
    for suspect in suspects:
        suspect.linked_records = linked.get(suspect.enterprise.pk, {})
    return suspects
