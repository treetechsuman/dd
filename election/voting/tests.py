from io import StringIO

from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError
from django.test import RequestFactory, TestCase, override_settings

from address.models import District, Municipality, Province
from elections.models import Election
from elections.national import NATIONAL_PARTIES
from party.models import INACTIVE, Party
from voting.limits import client_address
from voting.models import Vote, VoteChange, Voter
from voting.services import cast_vote
from voting.visitor import VOTER_COOKIE, VOTER_COOKIE_SALT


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

        cls.voter = Voter.objects.create(municipality=cls.mechinagar, is_adult=True)

    def cast(self, party, voter=None):
        return cast_vote(voter or self.voter, self.election, party)

    def test_voter_id_is_random_uuid(self):
        other = Voter.objects.create(municipality=self.damak, is_adult=True)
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

    def test_voter_who_has_not_said_18_or_over_cannot_vote(self):
        voter = Voter.objects.create(municipality=self.damak)
        with self.assertRaisesMessage(ValidationError, '18 or over'):
            self.cast(self.congress, voter=voter)
        self.assertEqual(Vote.objects.count(), 0)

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
        cache.clear()
        self.client.defaults['HTTP_HOST'] = 'localhost'

    def open_voting(self):
        self.election.voting_open = True
        self.election.save()

    def post(self, **overrides):
        data = {'municipality': self.unit.pk, 'adult': 'yes', 'party': self.congress.pk}
        data.update(overrides)
        return self.client.post('/vote/', data)

    def test_page_lists_places_and_parties(self):
        response = self.client.get('/vote/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'home province (state) in Nepal')
        self.assertContains(response, 'Mechinagar')        # in the place list sent with the page
        self.assertContains(response, 'नेपाली कांग्रेस')
        self.assertContains(response, 'party/symbols/38.png')  # symbol picture

    def test_closed_voting_shows_notice_and_saves_nothing(self):
        response = self.client.get('/vote/')
        self.assertContains(response, 'Voting is not open yet')
        response = self.post()
        self.assertContains(response, 'Voting is not open')
        self.assertEqual((Voter.objects.count(), Vote.objects.count()), (0, 0))

    def test_valid_vote_is_saved_and_the_results_page_says_thank_you_once(self):
        self.open_voting()
        response = self.post()
        self.assertRedirects(response, '/address/', fetch_redirect_response=False)
        vote = Vote.objects.get()
        self.assertEqual((vote.party, vote.municipality), (self.congress, self.unit))
        page = self.client.get('/address/')
        self.assertContains(page, 'Thank you, your vote is saved')
        self.assertContains(page, f'id="adMine" data-area="municipalities/{self.unit.pk}"')  # to their own result
        self.assertContains(page, 'See Mechinagar')
        self.assertNotContains(self.client.get('/address/'), 'Thank you')

    def test_results_are_only_for_people_who_have_voted(self):
        self.open_voting()
        page = self.client.get('/address/')
        self.assertContains(page, 'Vote first to see the results')
        self.assertNotContains(page, 'id="adMap"')
        self.assertIn('no-store', page['Cache-Control'])
        locked = self.client.get('/api/results/').json()
        self.assertTrue(locked['vote_first'])
        self.assertNotIn('areas', locked)
        self.post()
        self.assertContains(self.client.get('/address/'), 'id="adMap"')
        self.assertEqual(self.client.get('/api/results/').json()['areas']['nepal'], {'votes': 1})
        someone_else = self.client_class()
        self.assertContains(someone_else.get('/address/'), 'Vote first')
        self.assertNotIn('areas', someone_else.get('/api/results/').json())
        # Voting closed: nobody could vote to get in, so everyone may look.
        Election.objects.filter(pk=self.election.pk).update(voting_open=False)
        self.assertContains(someone_else.get('/address/'), 'id="adMap"')
        self.assertIn('areas', someone_else.get('/api/results/').json())

    def test_a_vote_shows_in_the_results_at_once(self):
        self.open_voting()
        self.post()
        area = f'municipalities/{self.unit.pk}'
        self.assertEqual(self.client.get('/api/results/').json()['areas'][area]['votes'], 1)
        with override_settings(RESULTS_MIN_VOTES=1):
            for party in (self.uml, self.congress):
                self.client.post('/vote/', {'party': party.pk})
                self.assertEqual(self.client.get('/api/results/').json()['areas'][area],
                                 {'votes': 1, 'parties': [[party.pk, 1]]})

    def test_under_18_is_refused_and_no_voter_is_kept(self):
        self.open_voting()
        response = self.post(adult='no')
        self.assertContains(response, '18 or over')
        self.assertEqual(Voter.objects.count(), 0)

    def test_missing_fields_show_messages(self):
        self.open_voting()
        response = self.client.post('/vote/', {})
        for message in ('Choose your local unit.', 'Tell us if you are 18 or over.', 'Pick a party.'):
            self.assertContains(response, message)

    def test_party_not_standing_is_refused(self):
        self.open_voting()
        other = Party.objects.create(name='Not Standing')
        response = self.post(party=other.pk)
        self.assertContains(response, 'Pick a party from the list.')
        self.assertEqual(Vote.objects.count(), 0)


class ReturningVoterTests(TestCase):
    """Task 13: the same browser keeps one vote and can change it."""

    @classmethod
    def setUpTestData(cls):
        province = Province.objects.create(name='Koshi Province', display_order=1)
        district = District.objects.create(province=province, name='Jhapa', display_order=1)
        cls.unit = Municipality.objects.create(district=district, name='Mechinagar', display_order=1)
        cls.other_unit = Municipality.objects.create(district=district, name='Damak', display_order=2)
        cls.election = Election.objects.get(name='Local Level Election 2027')
        cls.election.voting_open = True
        cls.election.save()
        cls.congress = Party.objects.create(name='Nepali Congress')
        cls.uml = Party.objects.create(name='CPN (UML)')
        cls.election.parties.add(cls.congress, cls.uml)

    def setUp(self):
        cache.clear()
        self.client.defaults['HTTP_HOST'] = 'localhost'

    def first_vote(self):
        return self.client.post('/vote/', {'municipality': self.unit.pk, 'adult': 'yes',
                                           'party': self.congress.pk})

    def test_first_vote_sets_a_signed_cookie(self):
        response = self.first_vote()
        cookie = response.cookies['dd_voter']
        self.assertTrue(cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Lax')
        self.assertIn(str(Voter.objects.get().pk), cookie.value)
        self.assertNotEqual(cookie.value, str(Voter.objects.get().pk))  # signed, not the bare id

    def test_returning_voter_sees_current_vote_and_only_the_party_list(self):
        self.first_vote()
        page = self.client.get('/vote/')
        self.assertContains(page, 'Your current vote')
        self.assertContains(page, 'Mechinagar, Jhapa')
        self.assertContains(page, 'Change my vote')
        self.assertNotContains(page, 'id="ageStep"')
        self.assertNotContains(page, 'id="ddPlaces"')

    def test_changing_vote_keeps_one_voter_and_one_vote(self):
        self.first_vote()
        response = self.client.post('/vote/', {'party': self.uml.pk})
        self.assertRedirects(response, '/address/', fetch_redirect_response=False)
        self.assertEqual((Voter.objects.count(), Vote.objects.count()), (1, 1))
        self.assertEqual(Vote.objects.get().party, self.uml)
        self.assertEqual(VoteChange.objects.count(), 2)
        self.assertContains(self.client.get('/address/'), 'Your vote is changed')

    def test_home_area_cannot_be_changed_by_a_returning_voter(self):
        self.first_vote()
        self.client.post('/vote/', {'party': self.uml.pk, 'municipality': self.other_unit.pk,
                                    'adult': 'no'})
        vote = Vote.objects.get()
        self.assertEqual(vote.municipality, self.unit)
        self.assertTrue(Voter.objects.get().is_adult)

    def test_same_party_again_says_unchanged(self):
        self.first_vote()
        self.client.post('/vote/', {'party': self.congress.pk})
        self.assertContains(self.client.get('/address/'), 'the same as before')
        self.assertEqual(VoteChange.objects.count(), 1)

    def test_forged_or_unknown_cookie_is_treated_as_a_new_voter(self):
        self.client.cookies['dd_voter'] = 'not-a-real-signed-value'
        page = self.client.get('/vote/')
        self.assertContains(page, 'id="ageStep"')
        self.assertNotContains(page, 'Your current vote')


class ResultsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        province = Province.objects.create(name='Koshi Province', display_order=1)
        cls.jhapa = District.objects.create(province=province, name='Jhapa', display_order=1)
        cls.ilam = District.objects.create(province=province, name='Ilam', display_order=2)
        cls.damak = Municipality.objects.create(district=cls.jhapa, name='Damak', display_order=1)
        cls.suryodaya = Municipality.objects.create(district=cls.ilam, name='Suryodaya', display_order=1)
        cls.province = province
        cls.election = Election.objects.get(name='Local Level Election 2027')
        cls.election.voting_open = True
        cls.election.save()
        cls.congress = Party.objects.create(name='Nepali Congress', symbol_image='party/symbols/1.png')
        cls.uml = Party.objects.create(name='CPN (UML)')
        cls.election.parties.add(cls.congress, cls.uml)

    def setUp(self):
        cache.clear()

    def vote(self, place, party, times=1):
        for _ in range(times):
            voter = Voter.objects.create(municipality=place, is_adult=True)
            cast_vote(voter, self.election, party)
        # This browser belongs to the last voter, so it may see the results.
        self.client.cookies[VOTER_COOKIE] = signing.get_cookie_signer(salt=VOTER_COOKIE + VOTER_COOKIE_SALT).sign(str(voter.pk))
        return voter

    def get(self):
        return self.client.get('/api/results/').json()

    def test_votes_add_up_at_every_level(self):
        self.vote(self.damak, self.congress, 2)
        self.vote(self.damak, self.uml, 3)
        self.vote(self.suryodaya, self.congress, 4)
        areas = self.get()['areas']
        self.assertEqual(areas[f'municipalities/{self.damak.pk}'],
                         {'votes': 5, 'parties': [[self.uml.pk, 3], [self.congress.pk, 2]]})
        self.assertEqual(areas[f'districts/{self.jhapa.pk}']['votes'], 5)
        for key in (f'provinces/{self.province.pk}', 'nepal'):
            self.assertEqual(areas[key], {'votes': 9, 'parties': [[self.congress.pk, 6], [self.uml.pk, 3]]})

    def test_few_votes_show_the_number_but_not_the_parties(self):
        self.vote(self.damak, self.congress, 4)
        results = self.get()
        self.assertEqual(results['areas'][f'municipalities/{self.damak.pk}'], {'votes': 4})
        self.assertEqual(results['parties'], {})

    def test_a_changed_vote_moves_to_the_new_party(self):
        voter = self.vote(self.damak, self.congress, 5)
        self.assertEqual(self.get()['areas']['nepal']['parties'], [[self.congress.pk, 5]])
        cast_vote(voter, self.election, self.uml)
        cache.clear()
        self.assertEqual(self.get()['areas']['nepal'], {'votes': 5, 'parties': [[self.congress.pk, 4], [self.uml.pk, 1]]})

    def test_results_switch_hides_everything_at_once(self):
        self.vote(self.damak, self.congress, 5)
        self.assertIn('areas', self.get())
        Election.objects.filter(pk=self.election.pk).update(results_public=False)
        results = self.get()
        self.assertFalse(results['results_public'])
        self.assertNotIn('areas', results)
        self.assertNotIn('parties', results)

    def test_read_only_and_never_shows_voters(self):
        voter = self.vote(self.damak, self.congress, 5)
        self.assertEqual(self.client.post('/api/results/').status_code, 405)
        text = self.client.get('/api/results/').content.decode()
        self.assertNotIn(str(voter.pk), text)

    def test_equal_votes_are_listed_alphabetically(self):
        self.vote(self.damak, self.congress, 3)
        self.vote(self.damak, self.uml, 3)
        self.assertEqual(self.get()['areas']['nepal']['parties'], [[self.uml.pk, 3], [self.congress.pk, 3]])


@override_settings(VOTE_LIMIT_NEW_PER_HOUR=3, VOTE_LIMIT_CHANGES_PER_HOUR=2, CLIENT_IP_HEADER='HTTP_CF_CONNECTING_IP')
class SpamLimitTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        province = Province.objects.create(name='Koshi Province', display_order=1)
        district = District.objects.create(province=province, name='Jhapa', display_order=1)
        cls.unit = Municipality.objects.create(district=district, name='Mechinagar', display_order=1)
        cls.election = Election.objects.get(name='Local Level Election 2027')
        cls.election.voting_open = True
        cls.election.save()
        cls.congress = Party.objects.create(name='Nepali Congress')
        cls.uml = Party.objects.create(name='CPN (UML)')
        cls.election.parties.add(cls.congress, cls.uml)

    def setUp(self):
        cache.clear()

    def new_browser_votes(self, address='203.0.113.5', **overrides):
        data = {'adult': 'yes', 'municipality': self.unit.pk, 'party': self.congress.pk, **overrides}
        return self.client_class().post('/vote/', data, HTTP_CF_CONNECTING_IP=address)

    def test_too_many_new_votes_from_one_address_are_refused(self):
        for _ in range(3):
            self.assertEqual(self.new_browser_votes().status_code, 302)
        refused = self.new_browser_votes()
        self.assertContains(refused, 'Too many votes', status_code=429)
        self.assertNotIn('dd_voter', refused.cookies)
        self.assertEqual((Voter.objects.count(), Vote.objects.count()), (3, 3))
        self.assertEqual(self.new_browser_votes('203.0.113.6').status_code, 302)  # someone else is fine

    def test_mistakes_on_the_form_do_not_count(self):
        for _ in range(5):
            self.assertEqual(self.new_browser_votes(party='').status_code, 200)
        self.assertEqual(self.new_browser_votes().status_code, 302)

    def test_changes_have_their_own_limit(self):
        self.client.post('/vote/', {'adult': 'yes', 'municipality': self.unit.pk, 'party': self.congress.pk})
        for party in (self.uml, self.congress):
            self.assertEqual(self.client.post('/vote/', {'party': party.pk}).status_code, 302)
        self.assertEqual(self.client.post('/vote/', {'party': self.uml.pk}).status_code, 429)
        self.assertEqual(Vote.objects.get().party, self.congress)

    def test_addresses(self):
        def address(**meta):
            return client_address(RequestFactory().get('/', **meta))
        self.assertEqual(address(HTTP_CF_CONNECTING_IP='2001:db8:1:2:aaaa::1'), address(HTTP_CF_CONNECTING_IP='2001:db8:1:2:bbbb::9'))
        self.assertEqual(address(HTTP_CF_CONNECTING_IP='::ffff:203.0.113.5'), '203.0.113.5')
        self.assertEqual(address(HTTP_CF_CONNECTING_IP='rubbish'), 'unknown')
        self.assertEqual(address(REMOTE_ADDR='10.0.0.1'), '10.0.0.1')
        with override_settings(CLIENT_IP_HEADER=''):  # not behind Cloudflare: the header can't be trusted
            self.assertEqual(address(HTTP_CF_CONNECTING_IP='203.0.113.5', REMOTE_ADDR='10.0.0.1'), '10.0.0.1')

    def test_the_address_itself_is_not_kept(self):
        self.new_browser_votes()
        self.assertFalse([key for key in cache._cache if '203.0.113.5' in key])


class NationalPartiesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.election = Election.objects.get(name='Local Level Election 2027')
        cls.national = [Party.objects.create(name=name, ecn_registration_number=number)
                        for number, name in NATIONAL_PARTIES.items()]
        cls.small = Party.objects.create(name='Small Party', ecn_registration_number='1')
        cls.election.parties.add(cls.small, *cls.national)
        province = Province.objects.create(name='Koshi Province', display_order=1)
        district = District.objects.create(province=province, name='Jhapa', display_order=1)
        cls.unit = Municipality.objects.create(district=district, name='Damak', display_order=1)

    def run_command(self):
        call_command('use_national_parties', stdout=StringIO())

    def test_only_national_parties_are_offered_and_the_pages_say_so(self):
        self.assertNotContains(self.client.get('/vote/'), 'national parties')
        self.run_command()
        self.run_command()  # safe to rerun
        page = self.client.get('/vote/')
        self.assertEqual([p.name for p in page.context['choices']], [*sorted(NATIONAL_PARTIES.values()), 'Other'])
        self.assertContains(page, 'Any party not listed here', count=1)
        self.assertContains(page, 'The 6 national parties')
        self.assertNotContains(page, 'id="partySearch"')
        self.assertContains(self.client.get('/about/'), 'the 6 national parties')
        self.assertContains(self.client.get('/about/'), 'choose Other')
        self.assertTrue(Party.objects.filter(pk=self.small.pk).exists())

    def test_a_vote_for_another_party_is_refused(self):
        self.run_command()
        self.election.voting_open = True
        self.election.save()
        cache.clear()
        answers = {'adult': 'yes', 'municipality': self.unit.pk}
        self.assertContains(self.client.post('/vote/', {**answers, 'party': self.small.pk}), 'Pick a party from the list.')
        self.assertEqual(Vote.objects.count(), 0)
        self.assertEqual(self.client.post('/vote/', {**answers, 'party': self.national[0].pk}).status_code, 302)
        self.assertEqual(Vote.objects.count(), 1)

    @override_settings(RESULTS_MIN_VOTES=1)
    def test_other_can_be_voted_for_and_is_counted_last_when_equal(self):
        self.run_command()
        self.election.voting_open = True
        self.election.save()
        cache.clear()
        other = Party.objects.get(name='Other')
        response = self.client.post('/vote/', {'adult': 'yes', 'municipality': self.unit.pk, 'party': other.pk})
        self.assertEqual(response.status_code, 302)
        cast_vote(Voter.objects.create(municipality=self.unit, is_adult=True), self.election, self.national[0])
        cache.clear()
        results = self.client.get('/api/results/').json()
        self.assertEqual(results['areas']['nepal']['parties'], [[self.national[0].pk, 1], [other.pk, 1]])
        self.assertEqual(results['parties'][str(other.pk)], {'name': 'अन्य (Other)', 'symbol': ''})
        self.assertContains(self.client.get('/vote/'), 'Your current vote')

    def test_changes_nothing_when_another_party_already_has_a_vote(self):
        voter = Voter.objects.create(municipality=self.unit, is_adult=True)
        Vote.objects.create(voter=voter, election=self.election, party=self.small, municipality=self.unit)
        with self.assertRaisesMessage(CommandError, 'other parties: 1'):
            self.run_command()
        self.assertEqual(self.election.parties.count(), 7)

    def test_changes_nothing_when_a_national_party_is_missing(self):
        Party.objects.filter(ecn_registration_number='38').update(status=INACTIVE)
        with self.assertRaisesMessage(CommandError, 'Nepali Congress'):
            self.run_command()
        self.assertEqual(self.election.parties.count(), 7)
