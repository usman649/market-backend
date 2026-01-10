from django.db import models
from ..abstract.SoftDelete_model import SoftDelete

ACTION_CHOICES = (
    (0, "Prepare"),
    (1, "Complete")
)


class Prepare(SoftDelete):
    click_trans_id = models.CharField(max_length=100)
    service_id = models.CharField(max_length=100)
    click_paydoc_id = models.CharField(max_length=100)
    merchant_trans_id = models.CharField(max_length=255, verbose_name='Order id')
    amount = models.FloatField()
    error = models.IntegerField(null=True, blank=True)
    error_note = models.CharField(max_length=255, null=True, blank=True)
    sign_time = models.CharField(max_length=255)
    sign_string = models.CharField(max_length=255)

    def __str__(self):
        return self.click_trans_id


class Complete(SoftDelete):
    click_trans_id = models.CharField(max_length=100)
    service_id = models.CharField(max_length=100)
    click_paydoc_id = models.CharField(max_length=100)
    merchant_trans_id = models.CharField(max_length=255, verbose_name='Order id')
    merchant_prepare_id = models.ForeignKey(Prepare, on_delete=models.PROTECT)
    amount = models.FloatField()
    error = models.IntegerField(null=True, blank=True)
    error_note = models.CharField(max_length=255, null=True, blank=True)
    sign_time = models.CharField(max_length=255)
    sign_string = models.CharField(max_length=255)

    def __str__(self):
        return self.click_trans_id


class Payment(SoftDelete):
    click_trans_id = models.CharField(max_length=100)
    prepare = models.ForeignKey(Prepare, on_delete=models.PROTECT)
    complete = models.ForeignKey(Complete, on_delete=models.PROTECT, null=True, blank=True)
    status = models.IntegerField(choices=ACTION_CHOICES, default=0)

    def __str__(self):
        return self.click_trans_id
