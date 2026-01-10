from rest_framework import serializers
from .models import ShippingAddress


class ShippingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingAddress
        fields = ('id', 'user', 'address_name', 'address', 'entrance',
                  'floor', 'apartment', 'latitude', 'longitude', 'main_address')

    def create(self, validated_data):
        request = self.context.get('request')
        main_address = ShippingAddress.objects.filter(user_id=request.user.id, main_address=True).first()
        if validated_data['main_address'] and main_address:
            main_address.main_address = False
            main_address.save(update_fields=['main_address'])
        elif not main_address:
            validated_data['main_address'] = True
        return super(ShippingCreateSerializer, self).create(validated_data)

    def update(self, instance, validated_data):
        request = self.context.get('request')
        main_address = ShippingAddress.objects.filter(user_id=request.user.id, main_address=True).first()
        if validated_data.get('main_address') and main_address:
            main_address.main_address = False
            main_address.save(update_fields=['main_address'])
        elif main_address and validated_data.get('main_address') is False and instance.id == main_address.id:
            print(validated_data)
            validated_data['main_address'] = True
        return super(ShippingCreateSerializer, self).update(instance, validated_data)


class ShippingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingAddress
        fields = ('id', 'address_name', 'address', 'entrance',
                  'floor', 'apartment', 'latitude', 'longitude', 'main_address')
