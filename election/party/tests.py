import os
import tempfile
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.test import TestCase
from rest_framework.test import APITestCase

from party.models import ACTIVE, INACTIVE, Party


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


class ImportPartiesTests(TestCase):
    HEADER = 'ecn_registration_number,name_ne,name,abbreviation,symbol_name\n'

    def write_csv(self, body, header=None):
        f = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8')
        f.write((self.HEADER if header is None else header) + body)
        f.close()
        self.addCleanup(os.remove, f.name)
        return f.name

    def run_import(self, path, *args):
        call_command('import_parties', path, *args, stdout=StringIO())

    def test_adds_parties(self):
        path = self.write_csv('1,नेपाली कांग्रेस,Nepali Congress,NC,Tree\n2,राष्ट्रिय दल,,,\n')
        self.run_import(path)
        congress = Party.objects.get(ecn_registration_number='1')
        self.assertEqual((congress.name, congress.name_ne, congress.abbreviation, congress.symbol_name),
                         ('Nepali Congress', 'नेपाली कांग्रेस', 'NC', 'Tree'))
        # No English name: falls back to the Nepali name.
        self.assertEqual(Party.objects.get(ecn_registration_number='2').name, 'राष्ट्रिय दल')

    def test_rerun_updates_in_place_and_keeps_admin_edits(self):
        path = self.write_csv('1,नेपाली कांग्रेस,Nepali Congress,NC,Tree\n')
        self.run_import(path)
        Party.objects.filter(ecn_registration_number='1').update(colour='#1A7F37')
        self.run_import(self.write_csv('1,नेपाली कांग्रेस,Nepali Congress,NC,Big Tree\n'))
        self.assertEqual(Party.objects.count(), 1)
        party = Party.objects.get()
        self.assertEqual((party.symbol_name, party.colour), ('Big Tree', '#1A7F37'))

    def test_deactivate_missing_is_opt_in(self):
        Party.objects.create(name='Merged Party', ecn_registration_number='9')
        Party.objects.create(name='Hand-added, no number')
        path = self.write_csv('1,नेपाली कांग्रेस,Nepali Congress,NC,Tree\n')
        self.run_import(path)
        self.assertEqual(Party.objects.get(ecn_registration_number='9').status, ACTIVE)
        self.run_import(path, '--deactivate-missing')
        self.assertEqual(Party.objects.get(ecn_registration_number='9').status, INACTIVE)
        self.assertEqual(Party.objects.get(name='Hand-added, no number').status, ACTIVE)

    def test_dry_run_saves_nothing(self):
        self.run_import(self.write_csv('1,नेपाली कांग्रेस,Nepali Congress,NC,Tree\n'), '--dry-run')
        self.assertEqual(Party.objects.count(), 0)

    def test_bad_csv_is_refused(self):
        with self.assertRaisesMessage(CommandError, 'missing column'):
            self.run_import(self.write_csv('1,x\n', header='number,name\n'))
        with self.assertRaisesMessage(CommandError, 'appears twice'):
            self.run_import(self.write_csv('1,क,,,\n1,ख,,,\n'))
        with self.assertRaisesMessage(CommandError, 'name_ne is empty'):
            self.run_import(self.write_csv('3,,English Only,,\n'))
        self.assertEqual(Party.objects.count(), 0)


class LinkPartySymbolsTests(TestCase):
    def test_links_existing_pictures_and_clears_missing_ones(self):
        congress = Party.objects.create(name='Nepali Congress', ecn_registration_number='38')
        no_picture = Party.objects.create(name='Party 13', ecn_registration_number='13', symbol_image='old.png')
        call_command('link_party_symbols', stdout=StringIO())
        congress.refresh_from_db()
        no_picture.refresh_from_db()
        self.assertEqual(congress.symbol_image, 'party/symbols/38.png')
        self.assertEqual(no_picture.symbol_image, '')
