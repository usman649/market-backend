from django.conf import settings
from django.db.models import Count
from rest_framework import serializers

from .models import (
    # Store,
    Product,
    ProductImage,
    Order,
    OrderItem,
    ORDER_TYPE_CHOICES,
    ProductComment,
    CommentImage,
    PromoCode,
    Category,
    ProductCommentAnswer,
    BasicProduct, PAYMENT_METHOD_CHOICES
)
from .repository.get_comparison_products import get_comparison_products
from .repository.get_filter_by_order import get_filter_by_order
from .shipping.serializers import ShippingSerializer
from ..authentication.models import User


# -----------------------------------------------Default serializers----------------------------------------------------

class CategorySerializer(serializers.ModelSerializer):
    count_product = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'icon', 'image', 'count_product']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['name'] = serializers.CharField(source=f'name_{language}')

    def get_count_product(self, instance):
        return instance.products_categories.aggregate(count=Count('id'))['count']


class CommentImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommentImage
        fields = ('id', 'image', 'comment')

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        request = self.context.get('request')

        if request and instance.image:
            representation['image'] = request.build_absolute_uri(instance.image.url)
        else:
            representation['image'] = None

        return representation


class CommentSerializer(serializers.ModelSerializer):
    images = serializers.SerializerMethodField()

    class Meta:
        model = ProductComment
        fields = ('id', 'user', 'name', 'product', 'rating', 'comment', 'images', 'created_at')

    def get_images(self, obj):
        queryset = obj.comment_images.all()
        serializer = CommentImageSerializer(queryset, many=True, context=self.context)
        return serializer.data

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['answers'] = CommentAnswerSerializer(ProductCommentAnswer.objects.filter(comment_answers=instance),
                                                  context=self.context, many=True).data
        return data


class CommentAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCommentAnswer
        fields = ['id', 'comment_answers', 'name', 'comment', 'created_at']


# class StoreSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Store
#         fields = ['id', 'legal_name', 'brand_name', 'description', 'logo', 'latitude', 'longitude',
#                   'store_location_name', 'customers_count', 'rating', 'rating_count', 'view_count',
#                   'free_shipping_distance']

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         request = self.context.get('request')
#         language = 'ru'
#         if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
#             language = request.META.get('HTTP_ACCEPT_LANGUAGE')
#         self.fields['working_time'] = serializers.CharField(source=f'working_time_{language}')

#     def to_representation(self, instance):
#         representation = super().to_representation(instance)
#         request = self.context.get('request')

#         if request and instance.logo:
#             representation['logo'] = request.build_absolute_uri(instance.logo.url)
#         else:
#             representation['logo'] = None

#         return representation


# class GetStoreSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Store
#         fields = ['id', 'brand_name', 'logo', 'latitude', 'longitude', 'store_location_name', 'working_time', 'rating',
#                   'rating_count', 'free_shipping_distance']

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         request = self.context.get('request')
#         language = 'ru'
#         if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
#             language = request.META.get('HTTP_ACCEPT_LANGUAGE')
#         self.fields['working_time'] = serializers.CharField(source=f'working_time_{language}')

#     def to_representation(self, instance):
#         representation = super().to_representation(instance)
#         request = self.context.get('request')

#         if request and instance.logo:
#             representation['logo'] = request.build_absolute_uri(instance.logo.url)
#         else:
#             representation['logo'] = None

#         return representation


# class StoreRetrieveSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Store
#         fields = ['id', 'legal_name', 'brand_name', 'description', 'logo', 'latitude', 'longitude',
#                   'store_location_name', 'customers_count', 'rating', 'rating_count', 'view_count', 'created_at',
#                   'working_time']

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         request = self.context.get('request')
#         language = 'ru'
#         if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
#             language = request.META.get('HTTP_ACCEPT_LANGUAGE')
#         self.fields['working_time'] = serializers.CharField(source=f'working_time_{language}')


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'product', 'image']

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        request = self.context.get('request')

        if request and instance.image:
            representation['image'] = request.build_absolute_uri(instance.image.url)
        else:
            representation['image'] = instance.image.url

        return representation


class ProductSerializer(serializers.ModelSerializer):
    images = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ['id', 'name', 'amount_type', 'price', 'discount_price', 'flag', 'discount', 'description',
                  'available', 'number_of_sales', 'rating', 'rating_count', 'view_count', 'free_shipping', 'pickup',
                  'images']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['name'] = serializers.CharField(source=f'name_{language}')
        self.fields['description'] = serializers.CharField(source=f'description_{language}')
        self.fields['amount_type'] = serializers.CharField(source=f'amount_type_{language}')

    def get_images(self, obj):
        queryset = ProductImage.objects.filter(product_id=obj.product_id)
        serializer = ProductImageSerializer(queryset, many=True, context=self.context)
        return serializer.data

    def to_representation(self, instance):
        request = self.context.get('request')
        data = super().to_representation(instance)
        # store = GetStoreSerializer(Store.objects.filter(id=instance.store_id).first(), context=self.context).data
        # data['store'] = store
        if (request and request.user and
                User.objects.filter(id=request.user.id, featured_products=instance.id).exists()):
            data['featured_product'] = True
        else:
            data['featured_product'] = False
        return data


class ProductMustViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = BasicProduct
        fields = ['name']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['name'] = serializers.CharField(source=f'name_{language}')


class ProductDetailSerializer(ProductSerializer):

    def to_representation(self, instance):
        user = self.context['request'].user
        comment = False
        if user is not None and user.is_authenticated:
            comment = ProductComment.objects.filter(user=user, product_id=instance.id).exists()
        data = super().to_representation(instance)
        data['comparison_products'] = ProductSerializer(get_comparison_products(instance.name, instance.id),
                                                        many=True, context=self.context).data
        data['related_products'] = ProductSerializer(get_filter_by_order(instance.id), many=True,
                                                     context=self.context).data
        data['is_comment'] = comment

        return data


class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = ('promocode', 'discount')


class OrderSerializer(serializers.ModelSerializer):
    promo_code = PromoCodeSerializer(read_only=True)

    class Meta:
        model = Order
        fields = ('id', 'user', 'full_name', 'phone_number', 'type', 'delivery_address',
                  'total_price', 'sale_price', 'sale_price_promo_code', 'delivery_price', 'status', 'promo_code',
                  'payment_method')


class OrderInfoSerializer(serializers.ModelSerializer):
    promo_code = PromoCodeSerializer(read_only=True)

    class Meta:
        model = Order
        fields = ('id', 'user', 'full_name', 'phone_number', 'type', 'delivery_address', 'total_price',
                  'sale_price', 'sale_price_promo_code', 'delivery_price', 'status', 'promo_code',
                  'created_at', 'payment_method', 'courier_full_name', 'courier_phone_number', 'courier_transport',
                  'courier_time')

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['order_income'] = instance.sale_price + instance.sale_price_promo_code
        return data


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ('id', 'order', 'product', 'quantity', 'price', 'discount_price')

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['product'] = ProductSerializer(instance.product, context=self.context).data
        return data


class OrderDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = (
            'id', 'user', 'full_name', 'phone_number', 'type', 'total_price', 'status', 'sale_price',
            'sale_price_promo_code', 'delivery_price', 'created_at', 'delivery_address', 'promo_code', 'payment_method',
            'courier_full_name', 'courier_phone_number', 'courier_transport', 'courier_time'
        )

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['order_items'] = OrderItemSerializer(
            OrderItem.objects.filter(order_id=instance.id), many=True, context=self.context).data
        representation['promo_code'] = PromoCodeSerializer(instance.promo_code, context=self.context).data
        representation['delivery_address'] = ShippingSerializer(instance.delivery_address, context=self.context).data
        return representation


# ---------------------------------------- Custom serializers-----------------------------------------------------------
class ProductFilterSerializer(serializers.Serializer):
    q = serializers.CharField(required=False)
    category = serializers.IntegerField(required=False)
    min_price = serializers.FloatField(required=False)
    max_price = serializers.FloatField(required=False)
    rating = serializers.FloatField(required=False)
    available = serializers.BooleanField(required=False)
    comments = serializers.BooleanField(required=False)
    discount = serializers.IntegerField(required=False)
    free_shipping = serializers.BooleanField(required=False)
    pickup = serializers.BooleanField(required=False)
    around_the_clock = serializers.BooleanField(required=False)
    # store = serializers.ListSerializer(child=serializers.IntegerField(), required=False)
    latitude = serializers.FloatField(required=False)
    longitude = serializers.FloatField(required=False)
    distance = serializers.IntegerField(required=False)


class ProductOrderSerializer(serializers.Serializer):
    product = serializers.IntegerField(required=True)
    quantity = serializers.IntegerField(required=True)

    def update(self, instance, validated_data):
        validated_data['status'] = validated_data['status']
        return super(ProductOrderSerializer, self).update(instance, validated_data)


class CommentCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=True)
    rating = serializers.IntegerField(required=False)
    comment = serializers.CharField(max_length=300, required=False)
    images = serializers.ListField(child=serializers.FileField(required=False), required=False)
    name = serializers.CharField(max_length=100, required=False)


class CreatedOrderSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=ORDER_TYPE_CHOICES)
    products = ProductOrderSerializer(many=True)
    full_name = serializers.CharField(max_length=100)
    phone_number = serializers.CharField(max_length=14)
    delivery_price = serializers.FloatField(required=False, allow_null=True)
    promocode = serializers.CharField(required=False, allow_blank=True)
    delivery_address = serializers.IntegerField(required=False)
    payment_method = serializers.ChoiceField(choices=PAYMENT_METHOD_CHOICES, required=False)


class BasicProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = BasicProduct
        fields = ('name', 'name_uz', 'name_ru', 'category', 'description', 'amount_type', 'barcode', 'is_verified')


class CreateProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = (
            'category', 'product', 'amount_type', 'name', 'name_uz', 'name_ru', 'price', 'entry_price',
            'discount_price', 'number_of_sales', 'available', 'discount', 'description', 'barcode',
        )
