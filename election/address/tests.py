from importlib import import_module
from io import StringIO

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase
from shapely.geometry import Point

from address.management.commands.fix_split_districts import outline
from address.models import District, Municipality, Province


class MapPageTests(TestCase):
    def test_side_list_is_nested_and_light(self):
        for p in range(2):
            province = Province.objects.create(name=f'Province {p}', display_order=p, coordinate='[[1.5,2.5]]')
            for d in range(2):
                district = District.objects.create(
                    province=province, name=f'District {p}{d}', display_order=d, coordinate='[[1.5,2.5]]')
                Municipality.objects.create(
                    district=district, name=f'Unit {p}{d}', display_order=1, coordinate='[[1.5,2.5]]')
        with self.assertNumQueries(4):  # the election, then one per level, however many areas there are
            response = self.client.get('/address/')
        for text in ('<summary>Province 1<', '<summary>District 10<', '>Unit 10<', 'id="adBoard"'):
            self.assertContains(response, text, count=1)
        self.assertNotContains(response, '[[1.5,2.5]]')


class SplitDistrictTests(TestCase):
    def test_reserve_land_is_part_of_its_district_and_province(self):
        # One square local unit per district; Rukum's touches the Dhorpatan Hunting Reserve.
        for name, lng, lat in (('Nawalpur', 84.1, 27.6), ('Rukum', 82.9, 28.6), ('Rukum Paschim', 82.3, 28.6)):
            province = Province.objects.create(name=f'{name} province', display_order=1)
            district = District.objects.create(province=province, name=name, display_order=1)
            corners = ((0, 0), (.1, 0), (.1, .1), (0, .1), (0, 0))
            box = ' '.join(f'{lng + x},{lat + y}' for x, y in corners)
            District.objects.filter(pk=district.pk).update(coordinate=box)
            Municipality.objects.create(district=district, name=name, display_order=1, coordinate=box)
        call_command('fix_split_districts', stdout=StringIO())
        reserve = Point(83.0314, 28.7272)
        self.assertTrue(outline(District.objects.get(name='Rukum')).contains(reserve))
        self.assertTrue(outline(Province.objects.get(name='Rukum province')).contains(reserve))
        self.assertFalse(outline(District.objects.get(name='Rukum Paschim')).contains(reserve))


class SpellingTests(TestCase):
    def test_metropolitan_is_fixed_and_nothing_else_changes(self):
        province = Province.objects.create(name='Bagmati Province', display_order=1)
        district = District.objects.create(province=province, name='Kathmandu', display_order=1)
        before = ['Kathmandu Metropolitian City', 'Hetauda Sub-Metropolitian City', 'Kirtipur Municipality']
        units = [Municipality.objects.create(district=district, name=name, display_order=1) for name in before]
        import_module('address.migrations.0006_fix_metropolitan_spelling').fix_spelling(apps, None)
        self.assertEqual([Municipality.objects.get(pk=unit.pk).name for unit in units],
                         ['Kathmandu Metropolitan City', 'Hetauda Sub-Metropolitan City', 'Kirtipur Municipality'])
