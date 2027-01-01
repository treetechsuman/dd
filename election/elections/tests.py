from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from rest_framework.test import APITestCase

from elections.models import Election
from party.models import INACTIVE, Party


class ElectionModelTests(TestCase):
    def test_local_election_2027_is_created_by_migration(self):
        election = Election.objects.get(name='Local Level Election 2027')
        self.assertTrue(election.is_active)
        self.assertFalse(election.voting_open)
        self.assertIsNone(election.election_date)

    def test_only_one_active_election_per_level(self):
        with self.assertRaises(IntegrityError):
            Election.objects.create(name='Another local election', level='local', is_active=True)

    def test_inactive_elections_are_unlimited(self):
        Election.objects.create(name='Old election A', is_active=False)
        Election.objects.create(name='Old election B', is_active=False)
        self.assertEqual(Election.objects.active().count(), 1)


class ElectionApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.election = Election.objects.get(name='Local Level Election 2027')
        congress = Party.objects.create(name='Nepali Congress')
        uml = Party.objects.create(name='CPN (UML)')
        merged = Party.objects.create(name='Old Merged Party', status=INACTIVE)
        Party.objects.create(name='Not Standing Party')
        cls.election.parties.add(congress, uml, merged)
        cls.old = Election.objects.create(name='Old election', is_active=False)

    def test_lists_active_election_with_its_active_parties_alphabetically(self):
        response = self.client.get('/api/elections/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual([e['name'] for e in data], ['Local Level Election 2027'])
        self.assertEqual([p['name'] for p in data[0]['parties']], ['CPN (UML)', 'Nepali Congress'])

    def test_inactive_election_is_hidden(self):
        self.assertEqual(self.client.get(f'/api/elections/{self.old.pk}/').status_code, 404)

    def test_writes_are_refused(self):
        self.assertEqual(self.client.post('/api/elections/', {'name': 'Fake'}).status_code, 405)
        self.assertEqual(self.client.patch(f'/api/elections/{self.election.pk}/', {'voting_open': True}).status_code, 405)


class AddPartiesToElectionTests(TestCase):
    def test_adds_active_parties_to_active_local_election_and_is_rerunnable(self):
        from io import StringIO
        from django.core.management import call_command
        Party.objects.create(name='Nepali Congress')
        Party.objects.create(name='CPN (UML)')
        Party.objects.create(name='Old Merged Party', status=INACTIVE)
        call_command('add_parties_to_election', stdout=StringIO())
        call_command('add_parties_to_election', stdout=StringIO())
        election = Election.objects.get(name='Local Level Election 2027')
        self.assertEqual(sorted(p.name for p in election.parties.all()), ['CPN (UML)', 'Nepali Congress'])


class ElectionSwitchesTests(TestCase):
    def run_command(self, *args):
        out = StringIO()
        call_command('election_switches', *args, stdout=out)
        return out.getvalue()

    def test_opens_and_closes_voting_and_hides_results(self):
        self.assertIn('voting closed, results shown', self.run_command())
        self.assertIn('voting open, results shown', self.run_command('--voting', 'open'))
        self.assertTrue(Election.objects.get().voting_open)
        self.assertIn('voting open, results hidden', self.run_command('--results', 'hidden'))
        self.assertIn('voting closed, results shown', self.run_command('--voting', 'closed', '--results', 'shown'))
        self.assertFalse(Election.objects.get().voting_open)
