import json
from rest_framework import status
from django.urls import reverse
from rest_framework.test import APITestCase
from apps.authentication.models import User


class DeleteShippingTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create(full_name='username', phone_number='+98949170242', gender='M',
                                        password='password')
        self.client.force_authenticate(user=self.user)

    def create_shipping(self):
        self.response = self.client.post(
            path=reverse('create_shipping'),
            data=json.dumps(
                {
                    "address_name": "string",
                    "address": "string",
                    "entrance": 0,
                    "floor": 0,
                    "apartment": 0,
                    "latitude": "lat",
                    "longitude": "lon",
                    "main_address": True
                }
            ),
            content_type='application/json'
        )
        self.assertEqual(self.response.status_code, status.HTTP_201_CREATED)

    def test_delete_shipping(self):
        self.create_shipping()

        response = self.client.delete(
            path=reverse('delete_shipping'),
            data=json.dumps({'id': self.response.data['result'].get('id')}),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_without_user(self):
        self.create_shipping()

        self.client.force_authenticate(user=None)
        response = self.client.delete(
            path=reverse('delete_shipping'),
            data=json.dumps({'id': 1}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_without_id(self):
        self.create_shipping()

        response = self.client.delete(
            path=reverse('delete_shipping'),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_with_wrong_id(self):
        self.create_shipping()

        response = self.client.delete(
            path=reverse('delete_shipping'),
            data=json.dumps({'id': 2}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
