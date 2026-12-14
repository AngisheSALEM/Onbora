import os
from time import sleep

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from kam.services.lead_image_search import ImageProviderError, refresh_lead_photos


class Command(BaseCommand):
    help = 'Actualise les photos publiques des leads avec un intervalle de 24 heures par fiche.'

    def add_arguments(self, parser):
        parser.add_argument('--loop', action='store_true')
        parser.add_argument('--lead', type=str)
        parser.add_argument('--limit', type=int, default=25)

    def handle(self, *args, loop, lead, limit, **options):
        if limit < 1:
            raise CommandError('--limit doit être supérieur à zéro.')
        while True:
            key = os.getenv('ONBORA_SERPAPI_API_KEY', '').strip()
            if key:
                try:
                    checked, changed = refresh_lead_photos(key, limit=limit, lead_id=lead)
                except ImageProviderError as error:
                    if not loop:
                        raise CommandError(str(error)) from None
                    self.stderr.write(str(error))
                    close_old_connections()
                    sleep(error.pause)
                    continue
                if checked or not loop:
                    self.stdout.write(f'{checked} leads recherchés, {changed} photos mises à jour.')
            elif not loop:
                raise CommandError('ONBORA_SERPAPI_API_KEY est absent.')
            if not loop:
                return
            close_old_connections()
            sleep(60)
