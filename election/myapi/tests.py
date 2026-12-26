from rest_framework.test import APITestCase

from address.models import District, Municipality, Province


class AddressApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.koshi = Province.objects.create(name='Koshi Province', display_order=1)
        cls.bagmati = Province.objects.create(name='Bagmati Province', display_order=3)
        cls.jhapa = District.objects.create(province=cls.koshi, name='Jhapa', display_order=1)
        cls.ilam = District.objects.create(province=cls.koshi, name='Ilam', display_order=2)
        cls.kathmandu = District.objects.create(province=cls.bagmati, name='Kathmandu', display_order=1)
        cls.mechinagar = Municipality.objects.create(district=cls.jhapa, name='Mechinagar', display_order=1)
        cls.damak = Municipality.objects.create(district=cls.jhapa, name='Damak', display_order=2)
        cls.ilam_mun = Municipality.objects.create(district=cls.ilam, name='Ilam', display_order=1)

    def names(self, response):
        return sorted(item['name'] for item in response.json())

    def test_lists_are_public(self):
        for url in ('/api/provinces/', '/api/districts/', '/api/municipalities/'):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_writes_are_refused(self):
        self.assertEqual(self.client.post('/api/provinces/', {'name': 'Fake'}).status_code, 405)
        self.assertEqual(self.client.put(f'/api/districts/{self.jhapa.pk}/', {'name': 'X'}).status_code, 405)
        self.assertEqual(self.client.patch(f'/api/municipalities/{self.damak.pk}/', {'name': 'X'}).status_code, 405)
        self.assertEqual(self.client.delete(f'/api/provinces/{self.koshi.pk}/').status_code, 405)
        self.assertEqual(Province.objects.count(), 2)
        self.assertEqual(Municipality.objects.get(pk=self.damak.pk).name, 'Damak')

    def test_districts_filtered_by_province(self):
        response = self.client.get('/api/districts/', {'province': self.koshi.pk})
        self.assertEqual(self.names(response), ['Ilam', 'Jhapa'])

    def test_municipalities_filtered_by_district(self):
        response = self.client.get('/api/municipalities/', {'district': self.jhapa.pk})
        self.assertEqual(self.names(response), ['Damak', 'Mechinagar'])

    def test_bad_filter_returns_empty_list(self):
        self.assertEqual(self.client.get('/api/municipalities/', {'district': 'abc'}).json(), [])
        self.assertEqual(self.client.get('/api/districts/', {'province': 99999}).json(), [])

    def test_only_the_full_municipality_list_leaves_out_boundaries(self):
        Municipality.objects.filter(pk=self.damak.pk).update(coordinate='[[87.7,26.6]]')
        with self.assertNumQueries(1):
            full = self.client.get('/api/municipalities/').json()
        self.assertEqual(len(full), 3)
        self.assertNotIn('coordinate', full[0])
        one_district = self.client.get('/api/municipalities/', {'district': self.jhapa.pk}).json()
        self.assertEqual(one_district[0]['coordinate'], '[[87.7,26.6]]')
        single = self.client.get(f'/api/municipalities/{self.damak.pk}/').json()
        self.assertEqual(single['coordinate'], '[[87.7,26.6]]')
