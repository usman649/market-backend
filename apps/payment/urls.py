from django.urls import path
from .views import PaymentView

urlpatterns = [
    path('prepare/', PaymentView.as_view({'post': 'prepare'}), name='payment'),
    path('complete/', PaymentView.as_view({'post': 'complete'}), name='payment'),
]
