from datetime import datetime

from apps.authentication.models import User
from django.core.exceptions import ValidationError
from django.db import models
from .shipping.models import ShippingAddress
from .utils import generate_promo_code
from ..abstract.SoftDelete_model import SoftDelete

ORDER_STATUS_CHOICES = (
    (0, "Ожидает оплаты"),
    (1, "Оплачено"),
    (2, "Принят"),
    (3, "В обработке"),
    (4, "В пути"),
    (5, "Готов к выдаче"),
    (6, "Доставлен"),
    (7, "Выдан"),
    (8, "Отменен"),
)

ORDER_TYPE_CHOICES = (
    ('D', 'DELIVERY'),
    ('T', 'TAKE_AWAY')
)

FLAG_TYPE_CHOICES = (
    ('new', "Новый"),
    ('sale', 'Распродажа'),
    ('free_ship', 'Бесплатная доставка')
)

PAYMENT_METHOD_CHOICES = (
    ('cash', 'Оплата наличными'),
    ('card', 'Оплата картой'),
)


# class Store(SoftDelete):
#     legal_name = models.CharField(max_length=100)
#     brand_name = models.CharField(max_length=100)
#     description = models.CharField(max_length=500)
#     logo = models.ImageField(upload_to="store")
#     customers_count = models.IntegerField(default=0)
#     around_the_clock = models.BooleanField(default=False)
#     free_shipping_distance = models.FloatField(default=0)
#     store_location_name = models.CharField(max_length=100)
#     latitude = models.FloatField()
#     longitude = models.FloatField()
#     working_time = models.CharField(max_length=250)
#     rating = models.FloatField(default=5)
#     rating_count = models.IntegerField(default=1)
#     view_count = models.IntegerField(default=0)
#     telegram_id = models.CharField(max_length=30, default=0)

#     def save(self, *args, **kwargs):
#         self.legal_name = self.legal_name.upper() if self.legal_name else None
#         self.brand_name = self.brand_name.upper() if self.brand_name else None
#         super().save(*args, **kwargs)

#     def __str__(self):
#         return self.legal_name

#     class Meta:
#         verbose_name = "Store"
#         verbose_name_plural = "Stores"

#     def deleted(self):
#         super().deleted()
#         for product in self.product_set.filter(deleted_at__isnull=True):
#             product.deleted()


class Category(SoftDelete):
    name = models.CharField(max_length=100)
    icon = models.ImageField(upload_to="icon")
    image = models.ImageField(upload_to="image")

    is_popular = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def deleted(self):
        super().deleted()

        related_objects = {
            'basicproduct_set': BasicProduct,
            'products_categories': Product,
        }

        for related_name, related_model in related_objects.items():
            related_objects_to_delete = getattr(self, related_name).filter(deleted_at__isnull=True)
            related_objects_to_delete.update(deleted_at=datetime.now())


class BasicProduct(SoftDelete):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    description = models.CharField(max_length=200)
    amount_type = models.CharField(max_length=100)
    amount_type_xlsx = models.CharField(max_length=100, null=True, blank=True)
    view_count = models.IntegerField(default=0)
    is_verified = models.BooleanField(default=False)
    barcode = models.CharField(null=True, blank=True, max_length=100)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "BasicProduct"
        verbose_name_plural = "BasicProducts"

    def deleted(self):
        super().deleted()

        related_objects = {
            'basic_products': Product,
            'product_images': ProductImage,
        }

        for related_name, related_model in related_objects.items():
            related_objects_to_delete = getattr(self, related_name).filter(deleted_at__isnull=True)
            related_objects_to_delete.update(deleted_at=datetime.now())


class Product(SoftDelete):
    # store = models.ForeignKey(Store, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products_categories")
    product = models.ForeignKey(BasicProduct, on_delete=models.CASCADE, related_name="basic_products")
    name = models.CharField(max_length=150, null=True, blank=True)
    price = models.FloatField(default=0)
    amount_type = models.CharField(max_length=100)
    description = models.CharField(max_length=200)
    entry_price = models.IntegerField(default=0)
    discount_price = models.FloatField(default=0)
    number_of_sales = models.IntegerField(default=0)
    available = models.PositiveIntegerField(default=0)
    discount = models.IntegerField(default=0)

    flag = models.CharField(max_length=10, choices=FLAG_TYPE_CHOICES, null=True, blank=True)

    free_shipping = models.BooleanField(default=False)
    pickup = models.BooleanField(default=False)

    rating = models.FloatField(default=5)
    rating_count = models.IntegerField(default=1)
    view_count = models.IntegerField(default=0)
    amount_type_xlsx = models.CharField(max_length=100, null=True, blank=True)
    barcode = models.CharField(null=True, blank=True, max_length=100)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.discount > 0:
            self.discount_price = self.price - self.price * self.discount / 100
        else:
            self.discount_price = self.price
        super().save(*args, **kwargs)

    # def clean(self):
    #     super().clean()
        # if not self.product.is_verified:
            # self.add_error(None, f"Hey! The product '{self.product.name}' hasn’t been verified yet. Please verify it first.")

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def deleted(self):
        super().deleted()

        related_objects = {
            'product_comments': ProductComment,
            'orderitem_set': OrderItem,
        }

        for related_name, related_model in related_objects.items():
            related_objects_to_delete = getattr(self, related_name).filter(deleted_at__isnull=True)
            related_objects_to_delete.update(deleted_at=datetime.now())


class ProductImage(SoftDelete):
    product = models.ForeignKey(BasicProduct, on_delete=models.CASCADE, related_name="product_images")
    image = models.ImageField(upload_to='products')

    def __str__(self):
        return self.product.name

    class Meta:
        verbose_name = "ProductImage"
        verbose_name_plural = "ProductImages"


class ProductCommentAnswer(SoftDelete):
    comment_answers = models.ForeignKey('ProductComment', on_delete=models.CASCADE, related_name="comment_answers")
    name = models.CharField(max_length=100, blank=True, null=True)
    comment = models.TextField(max_length=300, null=True, blank=True)

    def __str__(self):
        return f"{self.id}"

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        # self.name = self.comment_answers.product.store.brand_name
        super().save(*args, **kwargs)


class ProductComment(SoftDelete):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="product_comments")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_comments")
    rating = models.FloatField(default=0)
    name = models.CharField(max_length=100, blank=True, null=True)
    comment = models.TextField(max_length=300, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.id}"

    class Meta:
        ordering = ["-created_at"]

    def deleted(self):
        super().deleted()

        related_objects = {
            'comment_images': CommentImage,
            'comment_answers': ProductCommentAnswer,
        }

        for related_name, related_model in related_objects.items():
            related_objects_to_delete = getattr(self, related_name).filter(deleted_at__isnull=True)
            related_objects_to_delete.update(deleted_at=datetime.now())


class CommentImage(SoftDelete):
    comment = models.ForeignKey(ProductComment, on_delete=models.CASCADE, related_name="comment_images")
    image = models.FileField(upload_to='comment_images/')

    def __str__(self):
        return f"{self.id}"


class Order(SoftDelete):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100, blank=True)
    phone_number = models.CharField(max_length=14, blank=True)

    type = models.CharField(max_length=10, choices=ORDER_TYPE_CHOICES, default='D')
    payment_method = models.CharField(
        max_length=25,
        choices=PAYMENT_METHOD_CHOICES,
        default='card',
        blank=True, null=True
    )
    delivery_address = models.ForeignKey(ShippingAddress, on_delete=models.CASCADE, blank=True, null=True)
    total_price = models.FloatField(default=0)

    sale_price = models.FloatField(default=0)
    sale_price_promo_code = models.FloatField(default=0)
    delivery_price = models.FloatField(default=0)

    promo_code = models.ForeignKey('PromoCode', on_delete=models.PROTECT, blank=True, null=True)
    status = models.IntegerField(default=0, choices=ORDER_STATUS_CHOICES)

    courier_full_name = models.CharField(max_length=100, blank=True)
    courier_phone_number = models.CharField(max_length=100, blank=True)
    courier_transport = models.CharField(max_length=100, blank=True)
    courier_time = models.CharField(max_length=100, blank=True)


    def __str__(self):
        return f"{self.id}"

    class Meta:
        verbose_name = "Order"
        verbose_name_plural = "Orders"

    def deleted(self):
        super().deleted()
        for order_item in self.orderitem_set.filter(deleted_at__isnull=True):
            order_item.delete()


class OrderItem(SoftDelete):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    price = models.FloatField(default=0)
    discount_price = models.FloatField(default=0)
    quantity = models.IntegerField(default=0)

    def __str__(self):
        return f'Order: {self.order.id} - User: {self.order.user.full_name}'

    class Meta:
        verbose_name = "OrderItem"
        verbose_name_plural = "OrderItems"


class PromoCode(SoftDelete):
    promocode = models.CharField(max_length=10, unique=True, default=generate_promo_code)
    discount = models.IntegerField(default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.promocode

    class Meta:
        verbose_name = "Promo Code"
        verbose_name_plural = "Promo Codes"

    def save(self, *args, **kwargs):
        self.promocode = str(self.promocode).upper()
        super().save(*args, **kwargs)
