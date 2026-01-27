from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError

from .models import Product, Order, OrderItem, Category, ProductImage, PromoCode, ProductComment, CommentImage, \
    BasicProduct, ProductCommentAnswer, PromoCodeRule, PromoCodeUsage
from ..abstract.DeletedAtFilter_admins import CustomModelAdmin


# @admin.register(Store)
# class StoreAdmin(CustomModelAdmin):
#     list_display = ('id', 'legal_name', 'brand_name', 'customers_count', 'rating', 'view_count', 'deleted_at')
#     list_display_links = ('id', 'legal_name', 'brand_name')
#     list_filter = ('around_the_clock', 'rating')
#     search_fields = ('id', 'legal_name', 'brand_name')


class ProductImageAdmin(admin.TabularInline):
    exclude = ('deleted_at',)
    model = ProductImage
    extra = 1


@admin.register(BasicProduct)
class BasicProductAdmin(CustomModelAdmin):
    list_display = ('id', 'name', 'category', 'is_verified', 'deleted_at')
    list_display_links = ('id', 'name')
    list_filter = ('category', 'is_verified')
    search_fields = ('name', 'id')
    inlines = [ProductImageAdmin]

    def save_model(self, request, obj, form, change):
        all_products = Product.objects.filter(product_id=obj.id)
        if change:
            all_products.update(
                name=form.cleaned_data['name'],
                name_uz=form.cleaned_data['name_uz'],
                name_ru=form.cleaned_data['name_ru'],
                category=form.cleaned_data['category'],
                description=form.cleaned_data['description'],
                description_uz=form.cleaned_data['description_uz'],
                description_ru=form.cleaned_data['description_ru'],
                amount_type=form.cleaned_data['amount_type'],
                amount_type_uz=form.cleaned_data['amount_type_uz'],
                amount_type_ru=form.cleaned_data['amount_type_ru']
            )
        obj.save()


class ProductAdminForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'

    def clean_product(self):
        product = self.cleaned_data.get('product')
        if not getattr(product, 'is_verified', False):
            raise ValidationError("The associated BasicProduct is not verified.")
        return product

@admin.register(Product)
class ProductAdmin(CustomModelAdmin):
    form = ProductAdminForm
    list_display = (
        'id', 'name', 'category', 'price', 'discount_price', 'available', 'rating', 'view_count', 'is_active',
        "deleted_at")
    exclude = (
        'name', 'name_uz', 'name_ru', 'description', 'description_uz', 'description_ru', 'category', 'amount_type',
        'amount_type_uz', 'amount_type_ru', "deleted_at")
    list_display_links = ('id', 'name')
    search_fields = ('id', 'name')
    list_filter = ('category', 'is_active')

    def save_model(self, request, obj, form, change):
        basic_product = BasicProduct.objects.filter(id=obj.product_id).first()

        if not basic_product.is_verified:
            self.message_user(request, "The product should be verified.", level=messages.ERROR)
            return

        if basic_product.is_verified:
            obj.name = basic_product.name
            obj.name_uz = basic_product.name_uz
            obj.name_ru = basic_product.name_ru
            obj.description = basic_product.description
            obj.description_uz = basic_product.description_uz
            obj.description_ru = basic_product.description_ru
            obj.category_id = basic_product.category_id
            obj.amount_type = basic_product.amount_type
            obj.amount_type_uz = basic_product.amount_type_uz
            obj.amount_type_ru = basic_product.amount_type_ru

        super().save_model(request, obj, form, change)


class OrderItemAdmin(admin.TabularInline):
    exclude = ('deleted_at',)
    model = OrderItem
    extra = 1


@admin.register(Order)
class OrderAdmin(CustomModelAdmin):
    list_display = ('id', 'full_name', 'phone_number', 'type', 'total_price', 'status', "deleted_at")
    list_display_links = ('id', 'full_name', 'phone_number')
    list_filter = ('type',)
    search_fields = ('id', 'full_name', 'phone_number')
    inlines = [OrderItemAdmin]


@admin.register(OrderItem)
class OrderItemAdmin(CustomModelAdmin):
    list_display = ('id', 'order', 'product', 'quantity', "deleted_at")
    list_display_links = ('id', 'order', 'product')
    search_fields = ('id', 'order__type', 'product__name')


@admin.register(Category)
class CategoryAdmin(CustomModelAdmin):
    list_display = ('id', 'name', "deleted_at")
    list_display_links = ('id', 'name')
    search_fields = ('id', 'name')


@admin.register(PromoCode)
class PromoCode(CustomModelAdmin):
    list_display = ('id', 'promocode', 'discount', 'start_date', 'end_date', 'active', 'deleted_at')
    list_display_links = ('id', 'promocode',)
    search_fields = ('id', 'promocode')
    list_filter = ('active', 'start_date', 'end_date')


class ProductCommentAnswerAdmin(admin.TabularInline):
    model = ProductCommentAnswer
    extra = 1
    exclude = ('name', 'deleted_at')


@admin.register(ProductComment)
class ProductComment(CustomModelAdmin):
    list_display = ('id', 'product', 'name', 'comment', 'rating', "deleted_at")
    list_display_links = ('id', 'product', 'name')
    list_filter = ('rating',)
    search_fields = ('id', 'name', 'comment')
    inlines = [ProductCommentAnswerAdmin]


@admin.register(CommentImage)
class ProductComment(CustomModelAdmin):
    list_display = ('id', 'comment', 'deleted_at')
    list_display_links = ('id', 'comment')
    search_fields = ('id', 'comment__name', 'comment__comment')
    list_filter = ('comment__is_active',)


@admin.register(PromoCodeRule)
class PromoCodeRuleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "promocode",
        "product",
        "category",
        "created_at",
    )
    list_filter = (
        "promocode",
        "product",
        "category",
    )
    ordering = ("-created_at",)


@admin.register(PromoCodeUsage)
class PromoCodeUsageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "promocode",
        "order",
        "total",
        "created_at",
    )
    list_filter = (
        "promocode",
        "user",
        "order",
        "created_at",
    )
    ordering = ("-created_at",)
