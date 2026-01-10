from datetime import timedelta

from django.contrib.auth.hashers import make_password

from ..models import User, OTP
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class VerificationTest(APITestCase):
    def setUp(self):
        self.phone_number = "+998901234567"
        self.user = User.objects.create(phone_number=self.phone_number, password=make_password('root'))
        self.otp = OTP.objects.create(user=self.user)
        self.otp.expires_at = self.otp.created_at + timedelta(minutes=1)
        self.otp.save()

    def test_verification(self):
        data = {
            "otp_key": self.otp.otp_key,
            "otp_code": self.otp.otp_code
        }
        response = self.client.post(reverse('verify'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_verification_with_invalid_otp(self):
        data = {}
        response = self.client.post(reverse('verify'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'Invalid data')

    def test_verification_with_invalid_otp_key(self):
        data = {
            "OtpKey": "invalid",
            "OtpCode": self.otp.otp_code
        }
        response = self.client.post(reverse('verify'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'Invalid data')

    def test_verification_with_invalid_otp_code(self):
        data = {
            "OtpKey": self.otp.otp_key,
            "OtpCode": '12231'
        }
        response = self.client.post(reverse('verify'), data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'Invalid data')
