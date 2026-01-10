from django.contrib.auth.hashers import make_password
from rest_framework import serializers

from .models import User


class UserCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ['id', 'phone_number', 'full_name', 'gender', 'birth_date', 'password']

    def create(self, validated_data):
        # Hash the password before saving
        validated_data['password'] = make_password(validated_data['password'])
        return super(UserCreateSerializer, self).create(validated_data)

    def update(self, instance, validated_data):
        validated_data['password'] = make_password(self.context.get('password'))
        return super(UserCreateSerializer, self).update(instance, validated_data)


class UserGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'phone_number', 'full_name', 'gender', 'birth_date']


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'full_name', 'gender', 'birth_date']
