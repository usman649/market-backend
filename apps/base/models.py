from django.db import models
from datetime import datetime
from ..abstract.SoftDelete_model import SoftDelete


class FAQ(SoftDelete):
    question = models.CharField(max_length=300)
    answer = models.TextField(max_length=600)
    is_active = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Frequently Asked Question'
        verbose_name_plural = 'Frequently Asked Questions'

    def __str__(self):
        return str(self.id)


class AboutUs(SoftDelete):
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField(max_length=100)
    address_url = models.URLField(default='https://www.google.com/maps')
    telegram = models.CharField(max_length=30)
    facebook = models.CharField(max_length=30)
    instagram = models.CharField(max_length=30)
    app_qr_image = models.FileField(upload_to='app_qr_image/')

    class Meta:
        verbose_name = 'About Us'
        verbose_name_plural = 'About Us'

    def __str__(self):
        return str(self.id)


class Visitor(SoftDelete):
    ip_address = models.CharField(max_length=45)
    device = models.CharField(max_length=300)
    came_from = models.CharField(max_length=121, null=True, blank=True)

    class Meta:
        verbose_name = 'Visitor'
        verbose_name_plural = 'Visitors'
        ordering = ['-created_at']

    def __str__(self):
        return self.ip_address

    @staticmethod
    def get_ip_count_between_dates(start_date: datetime, end_date: datetime) -> int:
        """
        Get the count of IP addresses between the specified dates.
        """
        ip_count = Visitor.objects.filter(created_at__range=(start_date, end_date)).count()
        return ip_count


class Banner(SoftDelete):
    name = models.CharField(max_length=150)
    link = models.URLField()
    image = models.ImageField(upload_to='banner_image/')
    is_web = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Partner(SoftDelete):
    partner_name = models.CharField(max_length=150)
    logo = models.FileField(upload_to='partner-logo/')
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.partner_name


class DeleteButton(models.Model):
    delete_button = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'button'
