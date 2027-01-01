from django.conf import settings
from django.test import TestCase

from address.models import District, Municipality, Province
from elections.models import Election
from party.models import INACTIVE, Party


class LandingPageTests(TestCase):
    def test_landing_page_shows_live_numbers_and_menu(self):
        congress = Party.objects.create(name='Nepali Congress')
        uml = Party.objects.create(name='CPN (UML)')
        merged = Party.objects.create(name='Old Merged Party', status=INACTIVE)
        Party.objects.create(name='Not Standing Party')
        Election.objects.get().parties.add(congress, uml, merged)
        response = self.client.get('/', HTTP_HOST='localhost')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['party_count'], 2)  # active parties on offer only
        self.assertEqual(response.context['election'].name, 'Local Level Election 2027')
        for label in ('Vote', 'Results map', 'Parties', 'About'):
            self.assertContains(response, label)
        self.assertContains(response, 'Not official voting')


class ServerTests(TestCase):
    def test_health_check_needs_address_data(self):
        self.assertEqual(self.client.get('/healthz').status_code, 503)
        province = Province.objects.create(name='Koshi', display_order=1)
        district = District.objects.create(name='Jhapa', display_order=1, province=province)
        Municipality.objects.create(name='Mechinagar', display_order=1, district=district)
        self.assertEqual(self.client.get('/healthz').status_code, 200)

    def test_search_engines_are_asked_not_to_list_the_site(self):
        with self.settings(SITE_NOINDEX=True):
            self.assertEqual(self.client.get('/')['X-Robots-Tag'], 'noindex, nofollow')
        with self.settings(SITE_NOINDEX=False):
            self.assertNotIn('X-Robots-Tag', self.client.get('/'))

    def test_template_paths_work_on_linux(self):
        for template in settings.BASE_DIR.glob('*/templates/**/*.html'):
            self.assertNotRegex(template.read_text(encoding='utf-8'), r'\{%[^%]*\\', f'Backslash path in {template}')

    def test_map_page_opens(self):
        self.assertEqual(self.client.get('/address/').status_code, 200)
