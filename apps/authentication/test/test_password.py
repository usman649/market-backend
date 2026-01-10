import random
import time
from datetime import timedelta

from ..models import User, OTP
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth.hashers import check_password, make_password
from rest_framework_simplejwt.tokens import RefreshToken


class PasswordTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create(password=make_password('string'), phone_number='+998945009898',
                                        is_verified=True)
        self.user.save()

        self.refresh_token = RefreshToken.for_user(self.user)
        self.token = str(self.refresh_token.access_token)

    def test_update_password(self):
        response = self.client.patch(reverse('update_password'),
                                     data={'old_password': 'string', 'new_password': 'string'},
                                     HTTP_AUTHORIZATION=f'Bearer {self.token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_invalid_password(self):
        response = self.client.patch(reverse('update_password'),
                                     data={'old_password': random.randint(111111, 999999),
                                           'new_password': 'string'},
                                     HTTP_AUTHORIZATION=f'Bearer {self.token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_check_password(self):
        response = self.client.post(reverse('check_password'), data={'old_password': 'string'},
                                    HTTP_AUTHORIZATION=f'Bearer {self.token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_check_invalid_password(self):
        response = self.client.post(reverse('check_password'), data={'old_password': 'strings'},
                                    HTTP_AUTHORIZATION=f'Bearer {self.token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_password(self):
        response = self.client.patch(reverse('reset_password'), data={'phone_number': self.user.phone_number},
                                     HTTP_AUTHORIZATION=f'Bearer {self.token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reset_invalid_password(self):
        response = self.client.patch(reverse('reset_password'),
                                     data={'phone_number': f'+9989893{random.randint(1111111, 9999999)}'},
                                     HTTP_AUTHORIZATION=f'Bearer {self.token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
