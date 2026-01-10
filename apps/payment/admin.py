from django.contrib import admin
from .models import Prepare, Payment, Complete
from ..abstract.DeletedAtFilter_admins import CustomModelAdmin


# Register your models here.

@admin.register(Payment)
class PaymentAdmin(CustomModelAdmin):
    list_display = ('id', 'click_trans_id', 'status')


@admin.register(Prepare)
class PrepareAdmin(CustomModelAdmin):
    list_display = ('id', 'click_trans_id',)


@admin.register(Complete)
class CompleteAdmin(CustomModelAdmin):
    list_display = ('id', 'click_trans_id',)
