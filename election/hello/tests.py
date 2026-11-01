from django.test import TestCase

from party.models import INACTIVE, Party


class LandingPageTests(TestCase):
    def test_landing_page_shows_live_numbers_and_menu(self):
        Party.objects.create(name='Nepali Congress')
        Party.objects.create(name='CPN (UML)')
        Party.objects.create(name='Old Merged Party', status=INACTIVE)
        response = self.client.get('/', HTTP_HOST='localhost')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['party_count'], 2)  # active parties only
        self.assertEqual(response.context['election'].name, 'Local Level Election 2027')
        for label in ('Vote', 'Results map', 'Parties', 'About'):
            self.assertContains(response, label)
        self.assertContains(response, 'Not official voting')
