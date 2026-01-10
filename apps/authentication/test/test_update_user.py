from django.contrib.auth.hashers import make_password
from django.urls import reverse

from ..models import User
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken


class UpdateUserTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create(phone_number='+998935009898', password=make_password('<PASSWORD>'))
        self.user.save()

        self.token = RefreshToken.for_user(self.user)
        self.access_token = str(self.token.access_token)

    def test_update_user(self):
        response = self.client.patch(reverse('update'),
                                     data={'phone_number': '+998935009898', 'full_name': 'mirahmad', 'gender': 'M',
                                           'birth_date': '2023-12-31'},
                                     HTTP_AUTHORIZATION=f'Bearer {self.access_token}', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
