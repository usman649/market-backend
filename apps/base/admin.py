from django.contrib import admin

from .models import AboutUs
from .models import FAQ, Visitor, Banner, Partner, DeleteButton
from ..abstract.DeletedAtFilter_admins import CustomModelAdmin


@admin.register(FAQ)
class FAQAdmin(CustomModelAdmin):
    list_display = ('id', 'question', 'is_active', 'deleted_at')
    list_display_links = ('id', 'question')
    list_filter = ('is_active',)


@admin.register(AboutUs)
class AboutAdmin(CustomModelAdmin):
    list_display = ('id', 'phone', 'email', 'deleted_at')
    list_display_links = ('id', 'phone', 'email')


@admin.register(Visitor)
class VisitorAdmin(CustomModelAdmin):
    list_display = ('id', 'ip_address', 'device', 'deleted_at')
    list_display_links = ('id', 'ip_address')
    list_filter = ('created_at',)
    search_fields = ('id', 'ip_address', 'device')


@admin.register(Banner)
class BannerAdmin(CustomModelAdmin):
    list_display = ('id', 'name', 'is_published', 'deleted_at')
    list_display_links = ('id', 'name')
    list_filter = ('is_published',)
    search_fields = ('id', 'name')


@admin.register(Partner)
class PartnerAdmin(CustomModelAdmin):
    list_display = ('id', 'partner_name', 'is_published', 'deleted_at')
    list_display_links = ('id', 'partner_name')
    list_filter = ('is_published',)
    search_fields = ('id', 'partner_name')


@admin.register(DeleteButton)
class DeleteButtonAdmin(CustomModelAdmin):
    list_display = ('id', 'created_at', 'delete_button')
    list_display_links = ('id',)
