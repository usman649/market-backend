from django.db import models
from ..authentication.models import User
from ..abstract.SoftDelete_model import SoftDelete

TYPE_SUPPORT = (
    (0, "Closed"),
    (1, "Accepted"),
    (2, "Into processing"),
)


class Room(SoftDelete):
    name = models.CharField(max_length=100, default='Room')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rooms_user')

    status = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.id:
            super().save(*args, **kwargs)
            self.name = f"Room ID-{self.id} User id-{self.user.id}"
            self.save(update_fields=['name'])
        else:
            super().save(*args, **kwargs)

    class Meta:
        ordering = ('-created_at',)

    def deleted(self):
        super().deleted()
        for message in self.room.filter(deleted_at__isnull=True):
            message.delete()


class Message(SoftDelete):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='room')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user', null=True, blank=True)
    text = models.TextField(blank=True)
    image = models.ImageField(upload_to='messages/', null=True, blank=True)

    is_answered = models.BooleanField(default=True)

    def __str__(self):
        return self.room.name

    class Meta:
        ordering = ('created_at',)


class Support(SoftDelete):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='client')
    email = models.EmailField(max_length=254)
    topic = models.CharField(max_length=100)
    description = models.CharField(max_length=200)

    type = models.IntegerField(default=1, choices=TYPE_SUPPORT)

    def __str__(self):
        return self.email

    def deleted(self):
        super().deleted()
        for support in self.suport.filter(deleted_at__isnull=True):
            support.delete()


class SupportFile(SoftDelete):
    support = models.ForeignKey(Support, on_delete=models.CASCADE, related_name='suport')
    file = models.FileField(upload_to='supplies/', null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.support.email
