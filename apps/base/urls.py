from django.urls import path
from .views import BaseViewSet, delete_button, VisitorViewSet

urlpatterns = [
    path('base/faq/', BaseViewSet.as_view({'get': 'faq_list'})),
    path('base/about/', BaseViewSet.as_view({'get': 'about_us'})),
    path('base/banner/', BaseViewSet.as_view({'get': 'list_banners'})),
    path('base/partner/', BaseViewSet.as_view({'get': 'list_partner'})),
    path('base/statistics/', BaseViewSet.as_view({'get': 'get_statistics'})),
    path('base/delete_button/', delete_button),
    path('dashboard/active_users/', VisitorViewSet.as_view({'get': 'get_active_users'}),name='active_users'),
    path('dashboard/came_from_users/', VisitorViewSet.as_view({'get': 'get_users_came_from'}),name='came_from_users'),
]
