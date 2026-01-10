from rest_framework import serializers

from .models import Prepare, Complete


class PrepareSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prepare
        fields = ['id', 'click_trans_id', 'service_id', 'click_paydoc_id', 'merchant_trans_id', 'amount',
                  'error', 'error_note', 'sign_time', 'sign_string']


class CompleteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complete
        fields = ['id', 'click_trans_id', 'service_id', 'click_paydoc_id', 'merchant_trans_id', 'amount',
                  'error', 'error_note', 'sign_time', 'sign_string', 'merchant_prepare_id']
