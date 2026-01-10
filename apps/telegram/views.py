from django.shortcuts import render
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.response import Response
from rest_framework import status
from rest_framework.viewsets import ViewSet

from .models import TelegramUser
from .serializers import TelegramUserSerializer


class TelegramUserViewSet(ViewSet):
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('telegram_id', openapi.IN_QUERY, description="Telegram ID", type=openapi.TYPE_STRING),
        ],
        responses={200: TelegramUserSerializer()},
        tags=['Telegram User']
    )
    def check_user(self, request):
        telegram_id = request.query_params.get('telegram_id')
        if telegram_id:
            user = TelegramUser.get_telegram_id(telegram_id)
            if not user:
                return Response({'error': "Telegram ID not found", 'ok': True, 'user': False},
                                status=status.HTTP_200_OK)
            else:
                return Response({'result': TelegramUserSerializer(user).data, 'user': True, 'ok': True},
                                status=status.HTTP_200_OK)
        return Response({'error': "Telegram ID not found or not telegram_id", 'ok': False},
                        status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        request_body=TelegramUserSerializer(),
        responses={201: TelegramUserSerializer()},
        tags=['Telegram User']
    )
    def create_user(self, request):
        data = request.data
        user = TelegramUser.get_telegram_id(telegram_id=data['telegram_id'])
        if not user:
            serializer = TelegramUserSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_201_CREATED)
            return Response({'error': serializer.errors, 'ok': False}, status=status.HTTP_400_BAD_REQUEST)
        serializer = TelegramUserSerializer(user, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_201_CREATED)
        return Response({'error': serializer.errors, 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        responses={200: openapi.Response(description="Successful response", schema=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={'result': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={'telegram_id': openapi.Schema(type=openapi.TYPE_STRING),
                            'language': openapi.Schema(type=openapi.TYPE_STRING), }, ), ),
                        'ok': openapi.Schema(type=openapi.TYPE_BOOLEAN), }, ))},
        tags=['Telegram User']
    )
    def get_all_users(self, request):
        users = TelegramUser.objects.all().values('telegram_id', 'language')
        return Response({'result': users, 'ok': True}, status=status.HTTP_200_OK)
