from django.db import models
from apps.authentication.models import User
from ...abstract.SoftDelete_model import SoftDelete


class ShippingAddress(SoftDelete):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_shipping_address")
    address_name = models.CharField(max_length=250)
    address = models.CharField(max_length=250)
    entrance = models.IntegerField(blank=True, null=True)
    floor = models.IntegerField(blank=True, null=True)
    apartment = models.IntegerField(blank=True, null=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    main_address = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.address_name} — {self.address}"
