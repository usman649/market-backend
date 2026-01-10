from django.urls import path
from rest_framework import routers
from .views import TelegramUserViewSet

router = routers.DefaultRouter()

urlpatterns = [
    path('create/', TelegramUserViewSet.as_view({'post': 'create_user'})),
    path('check/', TelegramUserViewSet.as_view({'get': 'check_user'})),
    path('get-all-users/', TelegramUserViewSet.as_view({'get': 'get_all_users'}))
]

urlpatterns += router.urls
