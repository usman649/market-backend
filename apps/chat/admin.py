from django.contrib import admin
from .models import Room, Message, Support, SupportFile
from ..abstract.DeletedAtFilter_admins import CustomModelAdmin


class MessageAdmin(admin.TabularInline):
    model = Message
    extra = 1
    exclude = ('user', 'is_answered', 'deleted_at')


@admin.register(Room)
class RoomAdmin(CustomModelAdmin):
    list_display = ('id', 'name', 'status', 'deleted_at')
    list_display_links = ('id', 'name')
    list_filter = ('status',)
    search_fields = ('id', 'name')
    inlines = [MessageAdmin]


class SupportFileAdmin(admin.TabularInline):
    model = SupportFile
    extra = 1


@admin.register(Support)
class SupportAdmin(CustomModelAdmin):
    list_display = ('id', 'user', 'email', 'type', 'deleted_at')
    list_display_links = ('id', 'user', 'email')
    list_filter = ('type',)
    search_fields = ('id', 'email')
    inlines = [SupportFileAdmin]
