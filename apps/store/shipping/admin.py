from django.contrib import admin
from .models import ShippingAddress
from ...abstract.DeletedAtFilter_admins import CustomModelAdmin


@admin.register(ShippingAddress)
class ShippingAddressAdmin(CustomModelAdmin):
    list_display = ('id', 'address_name', 'address', 'main_address', 'deleted_at')
    list_display_links = ('id', 'address_name')
    search_fields = ('id', 'address_name', 'address')
