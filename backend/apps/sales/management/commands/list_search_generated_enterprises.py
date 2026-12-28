import csv
from collections import Counter

from django.core.management.base import BaseCommand

from sales.services.search_generated_enterprises import find_search_generated_enterprises


class Command(BaseCommand):
    help = (
        "Liste les fiches probablement fabriquées par l'ancienne recherche d'entreprises. "
        "Lecture seule : ne modifie et ne supprime rien."
    )

    def add_arguments(self, parser):
        parser.add_argument('--csv', dest='csv_path', help="Enregistre aussi la liste dans ce fichier CSV.")

    def handle(self, *args, **options):
        suspects = find_search_generated_enterprises()
        rows = [
            (
                suspect.enterprise.pk,
                suspect.enterprise.name,
                suspect.reason,
                suspect.enterprise.created_at.date().isoformat(),
                ", ".join(f"{name}: {total}" for name, total in sorted(suspect.linked_records.items())),
            )
            for suspect in suspects
        ]

        for pk, name, reason, created, linked in rows:
            self.stdout.write(f"#{pk} | {name} | {reason} | {created} | {linked or 'aucune donnée liée'}")

        totals = Counter(suspect.reason for suspect in suspects)
        detail = ", ".join(f"{reason}: {total}" for reason, total in sorted(totals.items()))
        self.stdout.write(f"{len(rows)} fiche(s) à vérifier{f' ({detail})' if detail else ''}. Aucune modification.")

        if options['csv_path']:
            with open(options['csv_path'], 'w', newline='', encoding='utf-8-sig') as output:
                writer = csv.writer(output, delimiter=';')
                writer.writerow(('id', 'nom', 'motif', 'creee_le', 'donnees_liees'))
                writer.writerows(rows)
            self.stdout.write(f"Liste enregistrée dans {options['csv_path']}.")
