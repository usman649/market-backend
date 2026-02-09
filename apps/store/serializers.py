from django.conf import settings
from django.db.models import Count
from rest_framework import serializers

from .models import (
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
    BasicProduct, PAYMENT_METHOD_CHOICES,
    PromoCodeUsage,
    PromoCodeRule
)
from .repository.get_comparison_products import get_comparison_products
from .repository.get_filter_by_order import get_filter_by_order
from .shipping.models import ShippingAddress
from .shipping.serializers import ShippingSerializer
from ..authentication.models import User
from ..authentication.serializers import UserGetSerializer
from django.db import transaction

# -----------------------------------------------Default serializers----------------------------------------------------

class CategorySerializer(serializers.ModelSerializer):
    count_product = serializers.SerializerMethodField()
    discount_price = serializers.IntegerField(read_only=True)
    total_sum = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'name_ru', 'name_uz', 'icon', 'image', 'count_product','created_at','discount_price','total_sum', 'is_popular']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['name'] = serializers.CharField(source=f'name_{language}')

    def get_count_product(self, instance):
        return instance.products_categories.aggregate(count=Count('id'))['count']


class CategoryDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "icon", "is_popular")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        language = 'ru'
        if request and request.META.get('HTTP_ACCEPT_LANGUAGE') in settings.MODELTRANSLATION_LANGUAGES:
            language = request.META.get('HTTP_ACCEPT_LANGUAGE')
        self.fields['name'] = serializers.CharField(source=f'name_{language}')


class CategoryStatisticsSerializer(serializers.ModelSerializer):
    orders_count = serializers.IntegerField()
    percent = serializers.FloatField()
    class Meta:
        model = Category
        fields=(
            'id',
            'name',
            'percent',
            'orders_count',

        )

class CategoryDateSerializer(serializers.Serializer):
    discount_price = serializers.IntegerField(read_only=True)
    total_sum = serializers.IntegerField(read_only=True)
    day = serializers.CharField(read_only=True)


class CategoryCountSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    icon = serializers.ImageField()
    image = serializers.ImageField()
    count_product = serializers.IntegerField()
    created_at = serializers.DateTimeField()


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
    category = CategoryDetailSerializer()

    class Meta:
        model = Product
        fields = ['id', 'category', 'name', 'description',
                  'amount_type', 'price', 'entry_price', 'discount', 'discount_price',
                  'available', 'view_count', "flag", 'number_of_sales', 'free_shipping', 'pickup', 'is_active',
                  'barcode', 'images']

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

        data.update({
            "name_uz": instance.name_uz,
            "name_ru": instance.name_ru,
            "amount_type_uz": instance.amount_type_uz,
            "amount_type_ru": instance.amount_type_ru,
            "description_uz": instance.description_uz,
            "description_ru": instance.description_ru,
        })

        data['comparison_products'] = ProductSerializer(get_comparison_products(instance.name, instance.id),
                                                        many=True, context=self.context).data
        data['related_products'] = ProductSerializer(get_filter_by_order(instance.id), many=True,
                                                     context=self.context).data
        data['is_comment'] = comment

        return data


class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = ('id', 'promocode', 'discount', 'start_date', 'end_date')

class OrderSerializer(serializers.ModelSerializer):
    promo_code = PromoCodeSerializer(read_only=True)

    class Meta:
        model = Order
        fields = ('id', 'user', 'full_name', 'phone_number', 'type', 'delivery_address',
                  'total_price', 'sale_price', 'sale_price_promo_code', 'delivery_price', 'status', 'promo_code',
                  'payment_method')


class PromoCodeUsageSerializer(serializers.ModelSerializer):
    user = UserGetSerializer(read_only=True)
    order = OrderSerializer(read_only=True)
    class Meta:
        model = PromoCodeUsage
        fields = (
            "id",
            "user",
            "order",
            "total",
            "created_at",
        )
class PromoCodeRuleSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    class Meta:
        model = PromoCodeRule
        fields = (
            "id",
            "promocode",
            "created_at",
            "product",
            "category",
        )

class PromoCodeDetailSerializer(serializers.ModelSerializer):
    usages_count = serializers.IntegerField(read_only=True)
    products = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()

    class Meta:
        model = PromoCode
        fields = (
            'id',
            'promocode',
            'max_quantity',
            'current_quantity',
            'discount',
            'start_date',
            'end_date',
            'active',
            'usages_count',
            'products',
            'categories',

        )



    def get_products(self, obj):
        request = self.context.get('request')
        products = (
            Product.objects
            .filter(promocoderule__promocode=obj, promocoderule__product__isnull=False)
            .distinct()
        )
        return ProductSerializer(
            products,
            many=True,
            context={'request': request}
        ).data

    def get_categories(self, obj):
        request = self.context.get('request')
        categories = (
            Category.objects
            .filter(promocoderule__promocode=obj, promocoderule__category__isnull=False)
            .distinct()
        )
        return CategorySerializer(
            categories,
            many=True,
            context={'request': request}
        ).data




class PromoCodeCreateSerializer(serializers.ModelSerializer):
    products = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    categories = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )

    class Meta:
        model = PromoCode
        fields = (
            "id",
            "promocode",
            "max_quantity",
            "discount",
            "start_date",
            "end_date",
            "active",
            "products",
            "categories",
        )

    def validate(self, attrs):
        products = attrs.get("products", [])
        categories = attrs.get("categories", [])

        if not products and not categories:
            raise serializers.ValidationError(
                "At least one product or category must be provided."
            )
        if products:
            existing_products = set(
                Product.objects.filter(id__in=products).values_list("id", flat=True)
            )
            missing_products = set(products) - existing_products
            if missing_products:
                raise serializers.ValidationError({
                    "response": f"Products not found with IDs: {list(missing_products)}"
                })

        if categories:
            existing_categories = set(
                Category.objects.filter(id__in=categories).values_list("id", flat=True)
            )
            missing_categories = set(categories) - existing_categories
            if missing_categories:
                raise serializers.ValidationError({
                    "response": f"Categories not found with IDs: {list(missing_categories)}"
                })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        products = validated_data.pop("products", [])
        categories = validated_data.pop("categories", [])

        promocode = super().create(validated_data)

        rules = []

        for product_id in products:
            rules.append(
                PromoCodeRule(
                    promocode=promocode,
                    product_id=product_id
                )
            )

        for category_id in categories:
            rules.append(
                PromoCodeRule(
                    promocode=promocode,
                    category_id=category_id
                )
            )

        PromoCodeRule.objects.bulk_create(rules)

        return promocode


class PromoCodeUpdateSerializer(serializers.ModelSerializer):
    products = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    categories = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )

    class Meta:
        model = PromoCode
        fields = (
            "id",
            "promocode",
            "max_quantity",
            "discount",
            "start_date",
            "end_date",
            "active",
            "products",
            "categories",
        )

    def validate(self, attrs):
        products = attrs.get("products", [])
        categories = attrs.get("categories", [])

        if products:
            existing_products = set(
                Product.objects.filter(id__in=products).values_list("id", flat=True)
            )
            missing_products = set(products) - existing_products
            if missing_products:
                raise serializers.ValidationError({
                    "response": f"Products not found with IDs: {list(missing_products)}"
                })

        if categories:
            existing_categories = set(
                Category.objects.filter(id__in=categories).values_list("id", flat=True)
            )
            missing_categories = set(categories) - existing_categories
            if missing_categories:
                raise serializers.ValidationError({
                    "response": f"Categories not found with IDs: {list(missing_categories)}"
                })

        return attrs


    @transaction.atomic
    def update(self, instance, validated_data):
        products = validated_data.pop("products", [])
        categories = validated_data.pop("categories", [])

        promo_code = super().update(instance,validated_data)
        PromoCodeRule.objects.filter(promocode=promo_code).delete()

        rules = []
        for product_id in products:
            rules.append(
                PromoCodeRule(
                    promocode=promo_code,
                    product_id=product_id,
                )
            )
        for category_id in categories:
            rules.append(
                PromoCodeRule(
                    promocode=promo_code,
                    category_id=category_id,
                )
            )

        PromoCodeRule.objects.bulk_create(rules)
        return promo_code



class ShippingAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingAddress
        fields = ('id', 'address', 'address_name', 'apartment', 'entrance', 'floor', 'latitude', 'longitude', 'main_address')


class OrderInfoSerializer(serializers.ModelSerializer):
    promo_code = PromoCodeSerializer(read_only=True)
    delivery_address = ShippingAddressSerializer(read_only=True)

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


class UserLastOrderSerializer(serializers.ModelSerializer):
    user = UserGetSerializer(read_only=True)

    class Meta:
        model = Order
        fields = (
            'user', 'id', 'full_name', 'phone_number', 'type', 'delivery_address', 'total_price',
            'sale_price', 'sale_price_promo_code', 'delivery_price', 'status', 'promo_code',
            'created_at', 'payment_method', 'courier_full_name', 'courier_phone_number', 'courier_transport',
            'courier_time'
        )

class CategoryDashboardSerializer(serializers.ModelSerializer):
    count_product = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'icon', 'image', 'count_product', 'created_at']

class DashboardResultSerializer(serializers.Serializer):
    category = CategoryDashboardSerializer()
    total_sum = serializers.FloatField()
    discount_sum = serializers.FloatField()
    profit = serializers.FloatField()
    orders_count = serializers.IntegerField()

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


class OrdersTotalSerializer(serializers.ModelSerializer):
    date = serializers.DateField(required=False)
    order_total = serializers.IntegerField(required=False)

    class Meta:
        model = Order
        fields = ('date', 'order_total')


class BasicProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BasicProduct
        fields = ("id", "category", 'name', "name_uz", "name_ru", 'description',
                  "description_uz", "description_ru", 'amount_type',
                  "amount_type_uz", "amount_type_ru", "amount_type_xlsx",
                  "is_verified", "barcode", "view_count")


class ProductCreateSerializer(serializers.ModelSerializer):
    images = serializers.ListField(
        child=serializers.ImageField(),
        write_only=True,
        required=False
    )
    image = ProductImageSerializer(source='product.product_images', read_only=True, many=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "name",
            "name_uz",
            "name_ru",
            "price",
            "amount_type",
            "amount_type_uz",
            "amount_type_ru",
            "description",
            "description_uz",
            "description_ru",
            "entry_price",
            "discount",
            "available",
            "flag",
            "free_shipping",
            "pickup",
            'barcode',
            'images',
            'image',
        ]

    def create(self, validated_data):
        images = validated_data.pop("images", [])

        basic_product = BasicProduct.objects.create(
            category=validated_data["category"],
            name=validated_data.get("name"),
            name_uz=validated_data.get("name_uz"),
            name_ru=validated_data.get("name_ru"),
            description=validated_data.get("description"),
            description_uz=validated_data.get("description_uz"),
            description_ru=validated_data.get("description_ru"),
            amount_type=validated_data.get("amount_type"),
            amount_type_uz=validated_data.get("amount_type_uz"),
            amount_type_ru=validated_data.get("amount_type_ru"),
            amount_type_xlsx=validated_data.get("amount_type_xlsx"),
            view_count=0,
            is_verified=validated_data.get("is_verified", True),
            barcode=validated_data.get("barcode"),
        )

        product = Product.objects.create(
            product=basic_product,
            **validated_data
        )

        for image in images:
            ProductImage.objects.create(
                product=basic_product,
                image=image
            )

        return product


class ProductUpdateSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        required=False
    )
    name = serializers.CharField(required=False)
    name_uz = serializers.CharField(required=False)
    name_ru = serializers.CharField(required=False)

    description = serializers.CharField(required=False)
    description_uz = serializers.CharField(required=False)
    description_ru = serializers.CharField(required=False)

    amount_type = serializers.CharField(required=False)
    amount_type_uz = serializers.CharField(required=False)
    amount_type_ru = serializers.CharField(required=False)

    price = serializers.FloatField(required=False)
    entry_price = serializers.IntegerField(required=False)
    discount = serializers.IntegerField(required=False)
    available = serializers.IntegerField(required=False)
    free_shipping = serializers.BooleanField(required=False)
    pickup = serializers.BooleanField(required=False)
    is_active = serializers.BooleanField(required=False)
    barcode = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    images = serializers.ListField(
        child=serializers.ImageField(),
        required=False
    )
    images_result = ProductImageSerializer(
        source="product.product_images",
        many=True,
        read_only=True
    )

    is_verified = serializers.BooleanField(required=False)

    def update(self, instance: Product, validated_data):
        basic_product = instance.product

        images = validated_data.pop("images", None)

        shared_fields = [
            "category",
            "name", "name_uz", "name_ru",
            "description", "description_uz", "description_ru",
            "amount_type", "amount_type_uz", "amount_type_ru",
            "barcode",
        ]

        product_fields = [
            "price",
            "entry_price",
            "discount",
            "available",
            "free_shipping",
            "pickup",
            "is_active",
        ]

        basic_product_fields = ["is_verified"]

        for field in shared_fields:
            if field in validated_data:
                value = validated_data[field]
                setattr(instance, field, value)
                setattr(basic_product, field, value)

        for field in product_fields:
            if field in validated_data:
                setattr(instance, field, validated_data[field])

        for field in basic_product_fields:
            if field in validated_data:
                setattr(basic_product, field, validated_data[field])

        if images is not None:
            basic_product.product_images.all().delete()
            for image in images:
                ProductImage.objects.create(
                    product=basic_product,
                    image=image
                )

        basic_product.save()
        instance.save()

        return instance
