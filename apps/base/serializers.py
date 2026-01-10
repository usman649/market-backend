from rest_framework import serializers
from .models import FAQ, AboutUs, Banner, Partner, DeleteButton
from django.conf import settings


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ('id', 'question', 'answer')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['question'] = serializers.CharField(source=f'question_{language}')
        self.fields['answer'] = serializers.CharField(source=f'answer_{language}')


class AboutUsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AboutUs
        fields = ('id', 'phone', 'email', 'address', 'telegram', 'facebook',
                  'instagram', 'app_qr_image', 'address_url'
                  )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['address'] = serializers.CharField(source=f'address_{language}')


class BannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banner
        fields = ('name', 'link', 'image')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['name'] = serializers.CharField(source=f'name_{language}')


class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = ['partner_name', 'logo']


class DeleteButtonSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeleteButton
        fields = ['id', 'delete_button']
