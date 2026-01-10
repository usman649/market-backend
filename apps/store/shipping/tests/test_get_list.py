import json
from rest_framework import status
from django.urls import reverse
from rest_framework.test import APITestCase
from apps.authentication.models import User


class GetListTest(APITestCase):
    def setUp(self):
        self.context = {
            "address_name": "string",
            "address": "string",
            "entrance": 0,
            "floor": 0,
            "apartment": 0,
            "latitude": "lat",
            "longitude": "lon",
            "main_address": True
        }
        self.user = User.objects.create(full_name='username', phone_number='+98949170242', gender='M',
                                        password='password')
        self.client.force_authenticate(user=self.user)

    def create_shipping(self):
        response = self.client.post(
            path=reverse('create_shipping'),
            data=json.dumps(self.context),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_get_list(self):
        self.create_shipping()

        list_result = self.client.get(
            path=reverse('list_shipping')
        )
        self.assertEqual(list_result.status_code, status.HTTP_200_OK)

    def test_without_user(self):
        self.create_shipping()

        self.client.force_authenticate(user=None)
        list_result = self.client.get(
            path=reverse('list_shipping')
        )
        self.assertEqual(list_result.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_check_data(self):
        self.create_shipping()

        list_result = self.client.get(
            path=reverse('list_shipping')
        )

        self.assertEqual(list_result.status_code, status.HTTP_200_OK)
        self.assertEqual(list_result.data.get('result')[0].get('address_name'), 'string')
        self.assertEqual(list_result.data.get('ok'), True)
        self.assertEqual(len(list_result.data.get('result')), 1)
