from modeltranslation.translator import translator, TranslationOptions

from .models import Category, Product, BasicProduct


class CategoryTranslationOptions(TranslationOptions):
    fields = ('name',)


translator.register(Category, CategoryTranslationOptions)


class BasicProductTranslationOptions(TranslationOptions):
    fields = ('name', 'description', 'amount_type')


translator.register(BasicProduct, BasicProductTranslationOptions)


class ProductTranslationOptions(TranslationOptions):
    fields = ('name', 'description', 'amount_type')


translator.register(Product, ProductTranslationOptions)
