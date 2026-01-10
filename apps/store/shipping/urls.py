from django.urls import path
from .views import ShippingAddressViewSet
from rest_framework.routers import DefaultRouter

router = DefaultRouter()

urlpatterns = [
    path('store/shipping/', ShippingAddressViewSet.as_view({'post': 'create'}), name='create_shipping'),
    path('store/shipping/list/', ShippingAddressViewSet.as_view({'get': 'list'}), name='list_shipping'),
    path('store/shipping/update/<int:pk>/', ShippingAddressViewSet.as_view({'patch': 'updateview'}),
         name='update_shipping'),
    path('store/shipping/delete/<int:pk>/', ShippingAddressViewSet.as_view({'delete': 'delete'}),
         name='delete_shipping'),
]

urlpatterns += router.urls
