from django.urls import path
from rest_framework import routers
from .views import UserViewSet, OtpViewSet, TokenRefreshView

router = routers.DefaultRouter()

urlpatterns = [
    path('register/', UserViewSet.as_view({'post': 'create'}), name='register'),
    path('login/', UserViewSet.as_view({'post': 'login'}), name='login'),
    path('user/',UserViewSet.as_view({'get': 'get_user_information'}), name='user'),
    path('user/detail/<int:pk>/', UserViewSet.as_view({'get': 'get_user_detail'}), name='user_detail'),


    path('resend/', OtpViewSet.as_view({'post': "resend"}), name='resend'),

    path('me/', UserViewSet.as_view({'get': 'auth_me'}), name='auth_me'),

    path('update/', UserViewSet.as_view({'patch': 'user_edit'}), name='update'),
    path('delete/account/', UserViewSet.as_view({'delete': 'delete_account'}), name='delete_account'),

    path('reset/password/', UserViewSet.as_view({'post': 'reset_password'}), name='reset_password'),
    path('update/password/<uuid:token>/', UserViewSet.as_view({'post': 'change_password'}),
         name='update_password'),
    path('verify/', OtpViewSet.as_view({'post': 'verify'}), name='verify'),
    path('check/reset_token/', OtpViewSet.as_view({'post': 'reset_password_verify'}),
         name='check_password_reset_token'),
    path('refresh/', TokenRefreshView.as_view(), name='refresh_token'),
]

urlpatterns += router.urls
