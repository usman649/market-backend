from rest_framework.test import APITestCase
from apps.authentication.models import User
from django.urls import reverse
import json
from rest_framework import status

from ..models import ShippingAddress


class ShippingTest(APITestCase):
    def setUp(self):
        self.context = {
            "address_name": "string",
            "address": "string",
            "entrance": 0,
            "floor": 0,
            "apartment": 0,
            "latitude": "string",
            "longitude": "string",
            "main_address": True
        }
        self.context_error = {
            "address_name": "string",
            "address": "string",
            "entrance": 0,
            "floor": 0,
            "apartment": 0,
            # "latitude": "string",
            # "longitude": "string",
            "main_address": True
        }
        self.user = User.objects.create(full_name='username', phone_number='+98949170242', gender='M',
                                        password='password')
        self.client.force_authenticate(user=self.user)

    def test_create(self):
        create_result = self.client.post(
            path=reverse('create_shipping'),
            data=json.dumps(self.context),
            content_type='application/json'
        )

        self.assertEqual(create_result.status_code, status.HTTP_201_CREATED)

    def test_create_error(self):
        create_result = self.client.post(
            path=reverse('create_shipping'),
            data=json.dumps(self.context_error),
            content_type='application/json'
        )
        self.assertEqual(create_result.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_without_user(self):
        self.client.force_authenticate(user=None)
        create_result = self.client.post(
            path=reverse('create_shipping'),
            data=json.dumps(self.context),
            content_type='application/json'
        )
        self.assertEqual(create_result.status_code, status.HTTP_401_UNAUTHORIZED)
