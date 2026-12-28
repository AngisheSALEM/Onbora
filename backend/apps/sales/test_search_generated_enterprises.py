from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from sales.models import Enterprise, VisitPreparation
from sales.services.search_generated_enterprises import (
    FULL_SIGNATURE,
    PARTIAL_SIGNATURE,
    SIMULATED_KAABU,
    find_search_generated_enterprises,
)


class SearchGeneratedEnterprisesTests(TestCase):
    def setUp(self):
        self.generated = Enterprise.objects.create(
            name="Tech Soft", website="https://techsoft.cd", sector="Technologie / Numérique",
            approximate_size="100-499 employés", location="Paris",
        )
        self.edited = Enterprise.objects.create(
            name="Google", website="https://google.cd", sector="Internet", location="Kinshasa",
        )
        self.simulated = Enterprise.objects.create(
            name="Orange Business Services", kaabu_organization_id="KB-345678901", location="Paris",
        )
        Enterprise.objects.create(name="Rawbank", website="https://www.rawbank.cd", location="Kinshasa")
        Enterprise.objects.create(name="Snel", website="https://snel.cd", crm_id="CRM-CD-0001")
        Enterprise.objects.create(name="Cabinet Martin", sector="Conseil", location="Paris")

    def test_only_matching_signatures_are_reported(self):
        reasons = {s.enterprise.pk: s.reason for s in find_search_generated_enterprises()}
        self.assertEqual(reasons, {
            self.generated.pk: FULL_SIGNATURE,
            self.edited.pk: PARTIAL_SIGNATURE,
            self.simulated.pk: SIMULATED_KAABU,
        })

    def test_command_reports_linked_records_and_changes_nothing(self):
        salesperson = User.objects.create_user(username='commercial', role=User.SALESPERSON)
        VisitPreparation.objects.create(enterprise=self.generated, salesperson=salesperson)
        before = list(Enterprise.objects.order_by('pk').values())
        output = StringIO()

        call_command('list_search_generated_enterprises', stdout=output)

        self.assertIn("Tech Soft | SIGNATURE_COMPLETE", output.getvalue())
        self.assertIn("VisitPreparation: 1", output.getvalue())
        self.assertEqual(list(Enterprise.objects.order_by('pk').values()), before)
