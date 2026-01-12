# import random
# from datetime import datetime

# from django.contrib.auth.hashers import make_password
# from rest_framework.test import APITestCase
# from rest_framework import status
# from django.urls import reverse

# from ..models import OrderItem, Product, Store, Category, PromoCode, ProductComment
# from ...authentication.models import User

# import random


# class FilterProductsTestCase(APITestCase):
#     def setUp(self):
#         self.store = Store.objects.create(legal_name="Test Store", description="Test Store",
#                                           logo='media/store/download_1.jpg', around_the_clock=False)
#         self.store2 = Store.objects.create(legal_name="Test Store2", description="Test Store",
#                                            logo='media/store/download_1.jpg', around_the_clock=True)
#         self.store3 = Store.objects.create(legal_name="Test Store23", description="Test Store",
#                                            logo='media/store/download_1.jpg', around_the_clock=True)

#         self.category = Category.objects.create(name='Test Category')

#         # Создаем пользователей
#         self.user1 = User.objects.create(full_name='username', phone_number='+98949170241', gender='M',
#                                          password='password')
#         self.user2 = User.objects.create(phone_number='+998901234567', password=make_password('root'), is_verified=True)

#         # Создаем продукты
#         for i in range(100):
#             store_id = random.choice([self.store.pk, self.store2.pk, self.store3.pk])  # Случайный выбор магазина
#             product = Product.objects.create(name=f"Product {i}", price=i + 50 * 100, amount_type=f'{i + 1} kg',
#                                              description='Product description', available=i + 20 * 10,
#                                              discount=random.randint(10, 100), store_id=store_id,
#                                              category_id=self.category.pk, free_shipping=random.randint(0, 1))
#             # Создаем комментарии для продуктов
#             ProductComment.objects.create(product=product, user=self.user1, rating=random.randint(3, 5),
#                                           name=self.user1.full_name, comment='comment')
#             ProductComment.objects.create(product=product, user=self.user2, rating=random.randint(3, 5),
#                                           name=self.user2.full_name, comment='comment')

#         self.client.force_authenticate(user=self.user2)  # Аутентифицируем клиента

#         self.filter_category = {"category": self.category.pk}
#         self.filter_min_max_price = {"min_price": 0, "max_price": 10000}
#         self.filter_rating = {"rating": 0}
#         self.filter_available = {"available": True}
#         self.filter_comments = {"comments": True}
#         self.filter_discount = {"discount": 0}
#         self.filter_free_shipping = {"free_shipping": True}
#         self.filter_pickup = {"pickup": True}
#         self.filter_around_the_clock = {"around_the_clock": True}
#         self.filter_store = {"store": [self.store.pk, self.store2.pk, self.store3.pk]}

#     def test_filter_category(self):
#         self.filter_category["category"] = 1
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_category)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(category_id=1).count())

#     def test_filter_invalid_category(self):
#         self.filter_category['category'] = "salom"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_category)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data['category'], [
#             "A valid integer is required."
#         ])

#     def test_filter_min_max_price(self):
#         self.filter_min_max_price["min_price"] = 1000
#         self.filter_min_max_price["max_price"] = 10000
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_min_max_price)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'],
#                          Product.objects.filter(
#                              discount_price__range=(1000, 10000)).count())

#     def test_filter_rating(self):
#         self.filter_rating['rating'] = 3
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_rating)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(rating__in=[3, 5]).count())

#     def test_filter_invalid_rating(self):
#         self.filter_rating['rating'] = "four"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_rating)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

#     def test_filter_availability(self):
#         self.filter_available['available'] = True
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_available)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(available__gt=1).count())

#     def test_filter_false_availability(self):
#         self.filter_available['available'] = False
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_available)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)

#     def test_filter_invalid_availability(self):
#         self.filter_available['available'] = "one"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_available)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

#     def test_filter_comments(self):
#         self.filter_comments['comments'] = True
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_comments)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'],
#                          Product.objects.filter(product_comments__exact=True).count())

#     def test_filter_false_comments(self):
#         self.filter_comments['comments'] = False
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_comments)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)

#     def test_filter_invalid_comments(self):
#         self.filter_comments['comments'] = "one"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_comments)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data['comments'], [
#             "Must be a valid boolean."
#         ])

#     def test_filter_discount(self):
#         self.filter_discount['discount'] = 90
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_discount)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(discount__gt=90).count())

#     def test_filter_invalid_discount(self):
#         self.filter_discount['discount'] = "one"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_discount)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data['discount'], [
#             "A valid integer is required."
#         ])

#     def test_filter_free_shipping(self):
#         self.filter_free_shipping['free_shipping'] = True
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_free_shipping)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(free_shipping=True).count())

#     def test_filter_false_free_shipping(self):
#         self.filter_free_shipping['free_shipping'] = False
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_free_shipping)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(free_shipping=False).count())

#     def test_filter_free_shipping_invalid(self):
#         self.filter_free_shipping['free_shipping'] = "one"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_free_shipping)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data['free_shipping'], [
#             "Must be a valid boolean."
#         ])

#     def test_filter_pickup(self):
#         self.filter_pickup['pickup'] = True
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_pickup)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(pickup=True).count())

#     def test_filter_false_pickup(self):
#         self.filter_pickup['pickup'] = False
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_pickup)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(pickup=False).count())

#     def test_filter_invalid_pickup(self):
#         self.filter_pickup['pickup'] = "one"
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_pickup)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data['pickup'], ["Must be a valid boolean."])

#     def test_filter_around_clock(self):
#         self.filter_around_the_clock['around_the_clock'] = True
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_around_the_clock)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'],
#                          Product.objects.filter(store__around_the_clock=True).count())

#     def test_filter_around_clock_false(self):
#         self.filter_around_the_clock['around_the_clock'] = False
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_around_the_clock)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'],
#                          Product.objects.filter(store__around_the_clock=False).count())

#     def test_filter_store(self):
#         self.filter_store['store'] = [1, 3]
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_store)
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['result']['totalElements'], Product.objects.filter(store_id__in=[1, 3]).count())
