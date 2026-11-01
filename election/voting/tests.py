from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from address.models import District, Municipality, Province
from elections.models import Election
from party.models import INACTIVE, Party
from voting.models import Vote, VoteChange, Voter, age_on
from voting.services import cast_vote

TODAY = date(2026, 11, 2)


class AgeTests(TestCase):
    def test_age_counts_whole_years(self):
        self.assertEqual(age_on(date(2008, 11, 2), TODAY), 18)   # 18th birthday today
        self.assertEqual(age_on(date(2008, 11, 3), TODAY), 17)   # tomorrow
        self.assertEqual(age_on(date(2008, 2, 29), date(2026, 2, 28)), 17)
        self.assertEqual(age_on(date(2008, 2, 29), date(2026, 3, 1)), 18)


class CastVoteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        province = Province.objects.create(name='Koshi Province', display_order=1)
        district = District.objects.create(province=province, name='Jhapa', display_order=1)
        cls.mechinagar = Municipality.objects.create(district=district, name='Mechinagar', display_order=1)
        cls.damak = Municipality.objects.create(district=district, name='Damak', display_order=2)

        cls.election = Election.objects.get(name='Local Level Election 2027')
        cls.election.voting_open = True
        cls.election.save()
        cls.congress = Party.objects.create(name='Nepali Congress')
        cls.uml = Party.objects.create(name='CPN (UML)')
        cls.not_standing = Party.objects.create(name='Not Standing Party')
        cls.merged = Party.objects.create(name='Merged Party', status=INACTIVE)
        cls.election.parties.add(cls.congress, cls.uml, cls.merged)

        cls.voter = Voter.objects.create(municipality=cls.mechinagar, date_of_birth=date(1990, 5, 1))

    def cast(self, party, voter=None):
        return cast_vote(voter or self.voter, self.election, party, today=TODAY)

    def test_voter_id_is_random_uuid(self):
        other = Voter.objects.create(municipality=self.damak, date_of_birth=date(1990, 5, 1))
        self.assertNotEqual(self.voter.pk, other.pk)
        self.assertEqual(len(str(self.voter.pk)), 36)

    def test_first_vote_copies_municipality_and_records_history(self):
        vote, changed = self.cast(self.congress)
        self.assertTrue(changed)
        self.assertEqual((vote.party, vote.municipality), (self.congress, self.mechinagar))
        change = VoteChange.objects.get()
        self.assertEqual((change.old_party, change.new_party), (None, self.congress))

    def test_changing_vote_keeps_one_vote_and_adds_history(self):
        self.cast(self.congress)
        vote, changed = self.cast(self.uml)
        self.assertTrue(changed)
        self.assertEqual(Vote.objects.count(), 1)
        self.assertEqual(Vote.objects.get().party, self.uml)
        self.assertEqual(
            [(c.old_party, c.new_party) for c in VoteChange.objects.all()],
            [(None, self.congress), (self.congress, self.uml)],
        )

    def test_same_party_again_changes_nothing(self):
        self.cast(self.congress)
        _, changed = self.cast(self.congress)
        self.assertFalse(changed)
        self.assertEqual(VoteChange.objects.count(), 1)

    def test_under_18_cannot_vote(self):
        young = Voter.objects.create(municipality=self.damak, date_of_birth=date(2008, 11, 3))
        with self.assertRaisesMessage(ValidationError, '18 or over'):
            self.cast(self.congress, voter=young)
        turns_18_today = Voter.objects.create(municipality=self.damak, date_of_birth=date(2008, 11, 2))
        self.cast(self.congress, voter=turns_18_today)
        self.assertEqual(Vote.objects.count(), 1)

    def test_future_date_of_birth_is_refused(self):
        unborn = Voter.objects.create(municipality=self.damak, date_of_birth=date(2030, 1, 1))
        with self.assertRaisesMessage(ValidationError, 'future'):
            self.cast(self.congress, voter=unborn)

    def test_party_must_be_standing_and_active(self):
        with self.assertRaisesMessage(ValidationError, 'not standing'):
            self.cast(self.not_standing)
        with self.assertRaisesMessage(ValidationError, 'not standing'):
            self.cast(self.merged)
        self.assertEqual(Vote.objects.count(), 0)

    def test_closed_voting_is_refused(self):
        self.election.voting_open = False
        self.election.save()
        with self.assertRaisesMessage(ValidationError, 'not open'):
            self.cast(self.congress)

    def test_database_allows_only_one_vote_per_voter_per_election(self):
        Vote.objects.create(voter=self.voter, election=self.election, party=self.congress,
                            municipality=self.mechinagar)
        with self.assertRaises(IntegrityError):
            Vote.objects.create(voter=self.voter, election=self.election, party=self.uml,
                                municipality=self.mechinagar)


class VotePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        province = Province.objects.create(name='Koshi Province', display_order=1)
        district = District.objects.create(province=province, name='Jhapa', display_order=1)
        cls.unit = Municipality.objects.create(district=district, name='Mechinagar', display_order=1)
        cls.election = Election.objects.get(name='Local Level Election 2027')
        cls.congress = Party.objects.create(name='Nepali Congress', name_ne='नेपाली कांग्रेस', symbol_name='रूख',
                                            symbol_image='party/symbols/38.png')
        cls.uml = Party.objects.create(name='CPN (UML)')
        cls.election.parties.add(cls.congress, cls.uml)

    def setUp(self):
        self.client.defaults['HTTP_HOST'] = 'localhost'

    def open_voting(self):
        self.election.voting_open = True
        self.election.save()

    def post(self, **overrides):
        data = {'municipality': self.unit.pk, 'date_of_birth': '1990-05-01', 'party': self.congress.pk}
        data.update(overrides)
        return self.client.post('/vote/', data)

    def test_page_lists_places_and_parties(self):
        response = self.client.get('/vote/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'home area in Nepal')
        self.assertContains(response, 'Mechinagar')        # in the place list sent with the page
        self.assertContains(response, 'नेपाली कांग्रेस')
        self.assertContains(response, 'party/symbols/38.png')  # symbol picture

    def test_closed_voting_shows_notice_and_saves_nothing(self):
        response = self.client.get('/vote/')
        self.assertContains(response, 'Voting is not open yet')
        response = self.post()
        self.assertContains(response, 'Voting is not open')
        self.assertEqual((Voter.objects.count(), Vote.objects.count()), (0, 0))

    def test_valid_vote_is_saved_and_thanks_page_shows_it(self):
        self.open_voting()
        response = self.post()
        self.assertRedirects(response, '/vote/done/')
        vote = Vote.objects.get()
        self.assertEqual((vote.party, vote.municipality), (self.congress, self.unit))
        done = self.client.get('/vote/done/')
        self.assertContains(done, 'Nepali Congress')
        self.assertContains(done, 'Mechinagar, Jhapa')

    def test_under_18_is_refused_and_no_voter_is_kept(self):
        self.open_voting()
        response = self.post(date_of_birth=f'{date.today().year - 10}-01-01')
        self.assertContains(response, '18 or over')
        self.assertEqual(Voter.objects.count(), 0)

    def test_missing_fields_show_messages(self):
        self.open_voting()
        response = self.client.post('/vote/', {})
        for message in ('Choose your local unit.', 'Enter your date of birth.', 'Pick a party.'):
            self.assertContains(response, message)

    def test_party_not_standing_is_refused(self):
        self.open_voting()
        other = Party.objects.create(name='Not Standing')
        response = self.post(party=other.pk)
        self.assertContains(response, 'Pick a party from the list.')
        self.assertEqual(Vote.objects.count(), 0)

    def test_done_page_without_a_vote_goes_back_to_the_form(self):
        self.assertRedirects(self.client.get('/vote/done/'), '/vote/')
