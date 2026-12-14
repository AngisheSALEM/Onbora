"""Parcs locaux comparables, adossés au catalogue Orange Business RDC."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from kam.services.enterprise_comparison_service import EnterpriseComparisonService
from sales.models import Enterprise, EnterpriseInstalledOffer
from sales.services.demo_installed_catalog import catalog_services


MARKER = 'kam_comparison_v1:'
# Le débit descendant Fibre Pro 90 et l'option Secure Access sont documentés
# sur les fiches publiques des offres, référencées dans le catalogue Onbora.
HOSPITALITY_PROFILES = (
    {
        'connectivity': ('internet_fibre_illimite', 'Internet illimité Fibre Pro 90', {'bandwidth_mbps': 100}),
        'cloud': ('microsoft_365', None, {'active_licenses_count': 8}),
        'sla': ('airbox_4g', None, {}),
        'equipment': ('business_gfu', None, {'active_licenses_count': 6}),
    },
    {
        'connectivity': ('liaison_specialisee_internet', 'Liaison spécialisée Internet sur fibre', {'bandwidth_mbps': 200}),
        'security': ('liaison_specialisee_internet', 'Firewall Secure Access – option liaison spécialisée', {}),
        'cloud': ('microsoft_365', None, {'active_licenses_count': 24}),
        'sla': ('liaison_specialisee_internet', 'Secours 4G TDD – liaison spécialisée', {}),
        'equipment': ('business_gfu', None, {'active_licenses_count': 18}),
    },
)


class Command(BaseCommand):
    help = 'Charge ou retire deux parcs locaux pour le comparateur KAM (hôtellerie).'

    def add_arguments(self, parser):
        parser.add_argument('enterprise_ids', type=int, nargs=2, metavar='ID')
        parser.add_argument('--remove', action='store_true', help='Retire les parcs créés par cette commande.')

    def handle(self, *args, enterprise_ids, remove, **options):
        if not settings.DEBUG or connection.vendor != 'sqlite':
            raise CommandError('Cette commande est réservée à une base SQLite de développement.')
        if len(set(enterprise_ids)) != 2:
            raise CommandError('Indiquez deux comptes distincts.')

        with transaction.atomic():
            result = self.remove_profiles(enterprise_ids) if remove else self.seed_profiles(enterprise_ids)
        self.stdout.write(self.style.SUCCESS(result))

    def remove_profiles(self, enterprise_ids):
        removed, _ = EnterpriseInstalledOffer.objects.filter(
            enterprise_id__in=enterprise_ids, is_demo=True, demo_key__startswith=MARKER,
        ).delete()
        return f'{removed} offres retirées.'

    def seed_profiles(self, enterprise_ids):
        accounts = Enterprise.objects.filter(
            pk__in=enterprise_ids, crm_record__isnull=True, crm_projection__isnull=True,
            dynamics_records__isnull=True,
        ).prefetch_related('installed_offers').in_bulk()

        if len(accounts) != 2:
            raise CommandError('Choisissez deux comptes locaux sans liaison CRM.')
        for account in accounts.values():
            if not (account.sector or '').casefold().startswith('hôtellerie'):
                raise CommandError('Les deux comptes doivent relever du secteur hôtellerie.')
            if any(not offer.is_demo or not (offer.demo_key or '').startswith(MARKER)
                   for offer in account.installed_offers.all()):
                raise CommandError(f'Le compte {account.pk} a déjà un parc ; aucune offre n’a été modifiée.')

        _, definitions, services = catalog_services()
        created = updated = 0
        for account_id, profile in zip(enterprise_ids, HOSPITALITY_PROFILES, strict=True):
            account = accounts[account_id]
            pillars = {pillar['id']: pillar for pillar in
                       EnterpriseComparisonService.get_sector_policy(account.sector)['pillars']}
            if profile.keys() - pillars.keys():
                raise CommandError('Le profil ne correspond plus aux piliers sectoriels actuels.')
            keys = []
            for pillar, (service_id, name, metrics) in profile.items():
                if service_id not in definitions:
                    raise CommandError(f'Offre locale introuvable dans le catalogue : {service_id}.')
                definition = definitions[service_id]
                key = f'{MARKER}{account_id}:{pillar}'
                keys.append(key)
                _, new = EnterpriseInstalledOffer.objects.update_or_create(
                    demo_key=key,
                    defaults={
                        'enterprise': account,
                        'service': services[definition.name],
                        'installed_offer_name': name or definition.name,
                        'sector_pillar_id': pillar,
                        'category': pillars[pillar]['category'],
                        'provider': 'ORANGE_BUSINESS',
                        'contract_status': 'ACTIVE',
                        'monthly_cost_mrr': None,
                        'bandwidth_mbps': metrics.get('bandwidth_mbps'),
                        'active_licenses_count': metrics.get('active_licenses_count'),
                        'is_demo': True,
                    },
                )
                created += int(new)
                updated += int(not new)
            EnterpriseInstalledOffer.objects.filter(
                enterprise=account, is_demo=True, demo_key__startswith=MARKER,
            ).exclude(demo_key__in=keys).delete()
        return f'{created} offres créées, {updated} mises à jour.'
