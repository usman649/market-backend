from modeltranslation.translator import translator, TranslationOptions
from .models import Banner, FAQ, AboutUs


class BannerTranslationOptions(TranslationOptions):
    fields = ('name',)


translator.register(Banner, BannerTranslationOptions)


class FAQTranslationOptions(TranslationOptions):
    fields = ('question', 'answer')


translator.register(FAQ, FAQTranslationOptions)


class AboutUsTranslationOptions(TranslationOptions):
    fields = ('address',)


translator.register(AboutUs, AboutUsTranslationOptions)
