from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APITestCase

from party.models import INACTIVE, Party


class PartyModelTests(TestCase):
    def test_parties_are_listed_alphabetically(self):
        Party.objects.create(name='Rastriya Swatantra Party')
        Party.objects.create(name='CPN (UML)')
        Party.objects.create(name='Nepali Congress')
        self.assertEqual(
            [p.name for p in Party.objects.all()],
            ['CPN (UML)', 'Nepali Congress', 'Rastriya Swatantra Party'],
        )

    def test_colour_must_be_hex(self):
        party = Party(name='Test Party', colour='green')
        with self.assertRaises(ValidationError):
            party.full_clean()
        party.colour = '#1A7F37'
        party.full_clean()

    def test_registration_number_is_optional_but_unique(self):
        Party.objects.create(name='Party A')
        Party.objects.create(name='Party B')  # two blanks are allowed
        Party.objects.create(name='Party C', ecn_registration_number='12')
        with self.assertRaises(Exception):
            Party.objects.create(name='Party D', ecn_registration_number='12')


class PartyApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.congress = Party.objects.create(name='Nepali Congress', abbreviation='NC')
        cls.uml = Party.objects.create(name='CPN (UML)', abbreviation='UML')
        cls.old = Party.objects.create(name='Old Merged Party', status=INACTIVE)

    def test_lists_active_parties_alphabetically(self):
        response = self.client.get('/api/parties/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([p['name'] for p in response.json()], ['CPN (UML)', 'Nepali Congress'])

    def test_inactive_party_is_hidden(self):
        self.assertEqual(self.client.get(f'/api/parties/{self.old.pk}/').status_code, 404)

    def test_writes_are_refused(self):
        self.assertEqual(self.client.post('/api/parties/', {'name': 'Fake'}).status_code, 405)
        self.assertEqual(self.client.delete(f'/api/parties/{self.congress.pk}/').status_code, 405)
        self.assertEqual(Party.objects.count(), 3)

    def test_address_api_root_still_works(self):
        self.assertEqual(self.client.get('/api/').status_code, 200)
        self.assertEqual(self.client.get('/api/provinces/').status_code, 200)
