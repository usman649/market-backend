from django.contrib import admin
from .models import TelegramUser
from ..abstract.DeletedAtFilter_admins import CustomModelAdmin


@admin.register(TelegramUser)
class TelegramUserAdmin(CustomModelAdmin):
    list_display = ('id', 'telegram_id', 'full_name')
    list_display_links = ('id', 'telegram_id', 'full_name')
    search_fields = ('telegram_id', 'full_name')
