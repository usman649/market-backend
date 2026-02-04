from datetime import timedelta
from uuid import uuid4

from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.decorators import permission_classes
from rest_framework.permissions import IsAuthenticated,AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from apps.store.repository.get_user_information import get_user_list
from .models import User, OTP, ChangePassword
from .serializers import UserCreateSerializer, UserGetSerializer, UserUpdateSerializer
from .utils import (
    _validate_user_by_phone_numer,
    _check_max_resend_limit,
    _generate_otp,
    _max_resend_limit_delete,
    _send_otp,
    _validate_date_otp,
    _validate_otp_code,
    _get_user_otp_key,
    _delete_otp_all,
    _user_login, _validate_otp_key_resend, _check_otp_not_exper)


class UserViewSet(ViewSet):
    @swagger_auto_schema(
        operation_description="Create User",
        operation_summary="Create User",
        request_body=UserCreateSerializer,
        responses={201: UserGetSerializer()},
        tags=['User Authentication']
    )
    def create(self, request):
        phone_number = request.data.get('phone_number', '')
        user = User.objects.filter(phone_number=phone_number, is_verified=False).first()

        check_error = _validate_user_by_phone_numer(phone_number)
        if check_error:
            return Response(check_error, status=status.HTTP_400_BAD_REQUEST)

        if user:
            all_otp = OTP.objects.filter(user=user)
            check_error = _check_max_resend_limit(all_otp)
            if check_error:
                return Response(check_error, status=status.HTTP_400_BAD_REQUEST)
            otp = _generate_otp(user.id)
            _max_resend_limit_delete(all_otp, new_otp=otp.otp_key)
        else:
            serializer = UserCreateSerializer(data=request.data)
            if serializer.is_valid():
                user = serializer.save()
                otp = _generate_otp(user.id)
            else:
                return Response({'result': '', 'error': serializer.errors, "ok": False},
                                status=status.HTTP_400_BAD_REQUEST)
        if not _send_otp(phone_number=user.phone_number, otp_code=otp.otp_code, type=otp.reset):
            otp.deleted()
            return Response({'result': '', 'error': 'Ошибка при отправке смс-сообщения', "ok": False},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response({'result': {"otp_key": otp.otp_key}, 'ok': True}, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_description="Authenticate User",
        operation_summary='Auth me',
        responses={200: UserGetSerializer()},
        tags=['User Authentication']
    )
    def auth_me(self, request):
        user = request.user
        user = User.objects.filter(id=user.id).first()
        if not user:
            return Response({'result': '', 'error': 'Invalid access_token ', 'ok': False},
                            status=status.HTTP_401_UNAUTHORIZED)
        return Response({'result': UserGetSerializer(user).data, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="Delete User",
        operation_summary='Delete User',
        responses={200: "Successfully deleted", 400: 'Bad request Invalid access_token', 401: "UNAUTHORIZED"},
        tags=['User Authentication']
    )
    @permission_classes([IsAuthenticated])
    def delete_account(self, request):
        user = request.user
        if user is None:
            return Response({'result': '', 'error': 'User not authenticated', 'ok': False},
                            status=status.HTTP_401_UNAUTHORIZED)
        user_obj = User.objects.filter(id=user.id).first()
        if not user_obj:
            return Response({'result': '', 'error': 'Bad request Invalid access_token', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        user_obj.deleted()
        return Response({'result': "Successfully deleted", 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description="User Login",
        operation_summary='User login',
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={'phone_number': openapi.Schema(type=openapi.TYPE_STRING, description='User phone number'),
                        'password': openapi.Schema(type=openapi.TYPE_STRING, description='User password'), },
            required=['phone_number', 'password'],
        ),
        responses={200: openapi.Response(description='Successful login',
                                         schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={
                                             'access_token': openapi.Schema(type=openapi.TYPE_STRING,
                                                                            description='access token'),
                                             'refresh_token': openapi.Schema(type=openapi.TYPE_STRING,
                                                                             description='refresh token')}))},
        tags=['User Authentication'])
    def login(self, request):
        check_error = _user_login(request.data)
        if isinstance(check_error, dict) and 'error' in check_error:
            return Response(check_error, status=status.HTTP_400_BAD_REQUEST)
        refresh = RefreshToken.for_user(check_error)
        access_token = str(refresh.access_token)
        return Response({'result': {'access_token': access_token, 'refresh_token': str(refresh)}, 'ok': True},
                        status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description='Reset Password',
        operation_summary='Reset Password',
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'phone_number': openapi.Schema(type=openapi.TYPE_STRING, description='User phone number')
            },
            required=['phone_number']
        ),
        responses={200: openapi.Response(description='otp_key',
                                         schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={
                                             'otp_key': openapi.Schema(type=openapi.TYPE_STRING,
                                                                       description='otp_key')}))},
        tags=['User Authentication']
    )
    def reset_password(self, request):
        data = request.data
        user = User.objects.filter(phone_number=data.get('phone_number', '')).first()
        # assert user is not None, BadRe('')
        if not user:
            return Response({'result': '', 'error': 'User does not exist'}, status=status.HTTP_400_BAD_REQUEST)
        all_otp = OTP.objects.filter(user_id=user.id)
        check_error = _check_max_resend_limit(all_otp)
        if isinstance(check_error, dict) and 'error' in check_error:
            return Response(check_error, status=status.HTTP_400_BAD_REQUEST)
        check_error = _check_otp_not_exper(all_otp)
        if check_error:
            return Response(check_error, status=status.HTTP_400_BAD_REQUEST)
        otp = _generate_otp(user.id, reset=True)
        _max_resend_limit_delete(all_otp, new_otp=otp.otp_key)
        if not _send_otp(type=otp.reset, phone_number=user.phone_number, otp_code=otp.otp_code):
            otp.deleted()
            return Response({"result": "", 'error': 'Произошла ошибка при отправке OTP-кода.', 'ok': True},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response({'result': {"otp_key": otp.otp_key}, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description='Update User',
        operation_summary='Update User',
        request_body=UserUpdateSerializer,
        responses={200: UserGetSerializer()},
        tags=['User Authentication']
    )
    def user_edit(self, request):
        user = request.user
        data = request.data
        user = User.objects.filter(id=user.id).first()
        if not user:
            return Response({'result': '', 'error': 'User not found', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        serializer = UserUpdateSerializer(user, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'result': UserGetSerializer(user).data, 'ok': True}, status=status.HTTP_200_OK)
        else:
            return Response({'result': '', 'error': serializer.errors, 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_description='Change Password',
        operation_summary='Change Password',
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'new_password': openapi.Schema(type=openapi.TYPE_STRING, description='New password')
            },
            required=['new_password']
        ),
        responses={200: openapi.Response('User password updated')},
        tags=['User Authentication']
    )
    def change_password(self, request, token: uuid4):
        change = ChangePassword.objects.filter(confirmed_key=token).first()
        if not change:
            return Response({'result': "", 'error': 'Not Found'}, status=status.HTTP_404_NOT_FOUND)
        elif change.expires_at < timezone.now():
            return Response({'result': "", 'error': 'Expired Token'}, status=status.HTTP_401_UNAUTHORIZED)

        user = User.objects.filter(id=change.user_id).first()
        serializer = UserCreateSerializer(
            user, data=request.data, partial=True, context={'password': request.data.get('new_password')}
        )
        if serializer.is_valid():
            serializer.save()
            change.deleted()
            return Response({'result': 'User password updated', 'ok': True}, status=status.HTTP_200_OK)
        else:
            return Response({'result': '', 'error': serializer.errors, 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_description='User',
        operation_summary='User',
        responses={200: UserGetSerializer()},
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='page',
                in_=openapi.IN_QUERY,
                description="User page",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description="User size",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='gender',
                in_=openapi.IN_QUERY,
                description="User gender",
                type=openapi.TYPE_STRING,
                enum=["M", "F"],
                required=False
            ),
            openapi.Parameter(
                name='search',
                in_=openapi.IN_QUERY,
                description="User search",
                type=openapi.TYPE_STRING,
            )

        ],
    )
    @permission_classes([IsAuthenticated])
    def get_user_information(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 20)
        gender = request.query_params.get('gender', None)
        search = request.query_params.get('search',None)
        user_list = get_user_list(context={'request': request}, page=page, size=size, gender=gender,search=search)
        return Response({'response': user_list, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description='User Detail',
        operation_summary='User Detail',
        responses={200: UserGetSerializer()},
        tags=['Dashboard']
    )
    @permission_classes([IsAuthenticated])
    def get_user_detail(self, request, pk=None):
        user = User.objects.filter(id=pk).first()
        if not user:
            return Response({'response': "", 'error': 'Not Found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UserGetSerializer(user, context={'request': request})
        return Response(data=serializer.data, status=status.HTTP_200_OK)


class OtpViewSet(ViewSet):
    @swagger_auto_schema(
        operation_description='Verify OTP',
        operation_summary='Verify OTP',
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'otp_key': openapi.Schema(type=openapi.TYPE_STRING,
                                          description='OTP key received during user creation'),
                'otp_code': openapi.Schema(type=openapi.TYPE_STRING,
                                           description='OTP code received during user creation'),
            },
            required=['otp_key', 'otp_code'],
        ),
        responses={200: openapi.Response('User verified')},
        tags=['User Authentication']
    )
    def verify(self, request):
        data = request.data
        check_error = _validate_date_otp(data)
        if isinstance(check_error, dict) and 'error' not in check_error:
            validate_otp = _validate_otp_code(check_error.get('otp_code'), check_error.get('otp_key'))
            if isinstance(validate_otp, dict) and 'error' in validate_otp:
                return Response(validate_otp, status=status.HTTP_400_BAD_REQUEST)
            user = _get_user_otp_key(check_error.get('otp_key'))

            if isinstance(user, dict):
                return Response(user, status=status.HTTP_400_BAD_REQUEST)
            user.is_verified = True
            user.save(update_fields=['is_verified'])
            _delete_otp_all(user.id)
            return Response({'result': 'User verified', 'ok': True}, status=status.HTTP_200_OK)
        return Response(check_error, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary="OTP verification to reset password",
        operation_description="OTP verification to reset password",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'otp_key': openapi.Schema(type=openapi.TYPE_STRING,
                                          description='OTP key received during user creation'),
                'otp_code': openapi.Schema(type=openapi.TYPE_STRING,
                                           description='OTP code received during user creation'),
            },
            required=['otp_key', 'otp_code'],
        ),
        responses={200: openapi.Response('User verified')},
        tags=['User Authentication']
    )
    def reset_password_verify(self, request):
        check_error_data = _validate_date_otp(request.data)
        if isinstance(check_error_data, dict) and 'error' in check_error_data:
            return Response(check_error_data, status=status.HTTP_400_BAD_REQUEST)
        check_error = _validate_otp_code(check_error_data.get('otp_code'), check_error_data.get('otp_key'), reset=True)
        if isinstance(check_error, dict) and 'error' in check_error:
            return Response(check_error, status=status.HTTP_400_BAD_REQUEST)
        token = ChangePassword.objects.create(user_id=check_error.user.id)
        expires_at = token.created_at + timedelta(minutes=2)
        token.expires_at = expires_at
        token.save()
        _delete_otp_all(check_error.user.id)
        return Response({'result': token.confirmed_key, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary='Resend Otp',
        operation_description='Resend Otp',
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'otp_key': openapi.Schema(type=openapi.TYPE_STRING,
                                          description='OTP key received during user creation'),
            },
            required=['otp_key'],
        ),
        responses={200: openapi.Response(description='New otp_key and otp_code resend')},
        tags=['User Authentication']
    )
    def resend(self, request):
        otp_key = request.data.get('otp_key')
        if not otp_key:
            return Response({'result': '', 'error': 'OTP key is missing', 'ok': True},
                            status=status.HTTP_400_BAD_REQUEST)
        check_error = _validate_otp_key_resend(otp_key)
        if isinstance(check_error, dict):
            return Response(check_error, status=status.HTTP_400_BAD_REQUEST)
        return Response({'result': {"otp_key": check_error}, 'ok': True}, status=status.HTTP_200_OK)


class TokenRefreshView(TokenRefreshView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_summary="Token refresh",
        operation_description="Token refresh",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'refresh': openapi.Schema(type=openapi.TYPE_STRING, description='Refresh Token')
            },
            required=['refresh']
        ),
        responses={200: openapi.Response(description='Successful login',
                                         schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={
                                             'access_token': openapi.Schema(type=openapi.TYPE_STRING,
                                                                            description='access token'),
                                             'refresh_token': openapi.Schema(type=openapi.TYPE_STRING,
                                                                             description='refresh token')}))},
        tags=['Authorization Token Refresh']
    )
    def post(self, request, *args, **kwargs):
        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return Response({'error': 'Refresh token is required', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

        try:
            refresh_token_obj = RefreshToken(refresh_token)
            user_id = refresh_token_obj.payload.get('user_id')
            if user_id:
                user = User.objects.filter(id=user_id).first()
                if user:
                    refresh_token_new = RefreshToken.for_user(user)
                    return Response(
                        {'result': {'access_token': str(refresh_token_new.access_token),
                                    'refresh_token': str(refresh_token_new)}, 'ok': True},
                        status=status.HTTP_200_OK)
            raise TokenError('Invalid refresh token')
        except TokenError as e:
            return Response({'error': str(e), 'ok': False}, status=status.HTTP_401_UNAUTHORIZED)
