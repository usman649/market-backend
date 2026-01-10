from rest_framework import serializers
from .models import Room, Message, Support, SupportFile


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'text', 'image', 'user', 'room', 'is_answered', 'created_at']


class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ['id', 'name', 'user', 'status', 'created_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['messages'] = MessageSerializer(Message.objects.filter(room_id=instance.id), context=self.context,
                                             many=True).data
        return data


class SupportFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportFile
        fields = ['id', 'file', 'created_at']


class SupportSerializer(serializers.ModelSerializer):
    files = SupportFileSerializer(many=True, read_only=True)

    class Meta:
        model = Support
        fields = ['id', 'email', 'user', 'topic', 'description', 'type', 'created_at', 'files']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['files'] = SupportFileSerializer(SupportFile.objects.filter(support_id=instance.id), context=self.context,
                                              many=True).data
        return data
