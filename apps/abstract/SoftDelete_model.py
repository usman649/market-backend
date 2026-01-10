from datetime import datetime

from django.db import models


class BaseModelManagerNoDeleted(models.Manager):
    def get_queryset(self, ):
        return super().get_queryset().filter(deleted_at__isnull=False)


class BaseModelManager(models.Manager):
    def get_queryset(self, ):
        return super().get_queryset().filter(deleted_at__isnull=True)


class SoftDelete(models.Model):
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def deleted(self):
        self.deleted_at = datetime.now()
        self.save()

    class Meta:
        abstract = True

    objects = BaseModelManager()
    objects_no_deleted = BaseModelManagerNoDeleted()
