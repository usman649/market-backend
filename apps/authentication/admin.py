from django.contrib import admin
from django import forms
from apps.store.models import Product
from .models import User, OTP
from ..abstract.DeletedAtFilter_admins import CustomModelAdmin


class UserAdminForm(forms.ModelForm):
    class Meta:
        model = User
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance = kwargs.get('instance')
        if instance:
            if instance.featured_products:
                featured_products = Product.objects.filter(id__in=instance.featured_products.all())
            else:
                featured_products = Product.objects.none()
        else:
            featured_products = Product.objects.none()

        self.fields['featured_products'] = forms.ModelMultipleChoiceField(queryset=featured_products, required=False)


@admin.register(User)
class UserAdmin(CustomModelAdmin):
    list_display = ['id', 'phone_number', 'full_name', 'gender', 'is_active', 'is_verified', 'deleted_at']
    list_display_links = ['id', 'phone_number']
    list_filter = ['is_active', 'is_verified', 'gender',]
    search_fields = ('id', 'phone_number', 'full_name',)
    form = UserAdminForm


@admin.register(OTP)
class OtpAdmin(CustomModelAdmin):
    list_display = ['id', 'user', 'otp_key', 'otp_code', 'deleted_at']
    list_display_links = ['id', 'user', 'otp_key', ]
    list_filter = ['reset']
