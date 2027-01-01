from django.test import TestCase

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
        with self.assertNumQueries(3):  # one per level, however many areas there are
            response = self.client.get('/address/')
        for text in ('<summary>Province 1<', '<summary>District 10<', '>Unit 10<', 'id="adBoard"'):
            self.assertContains(response, text, count=1)
        self.assertNotContains(response, '[[1.5,2.5]]')
