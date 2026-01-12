# import json
# import random
# from datetime import datetime, timedelta

# from django.urls import reverse
# from rest_framework import status
# from rest_framework.test import APITestCase

# from ..models import OrderItem, Product, Store, Category, PromoCode
# from ...authentication.models import User


# class OrderTest(APITestCase):
#     @classmethod
#     def setUpClass(cls):
#         super().setUpClass()
#         cls.store = Store.objects.create(legal_name="Test Store", description="Test Store",
#                                          logo='media/store/download_1.jpg')
#         cls.category = Category.objects.create(name='Test Category')
#         cls.promocode = PromoCode.objects.create(discount=100, start_date=datetime.now(),
#                                                  end_date=datetime.now() + timedelta(days=1))
#         for i in range(10):
#             Product.objects.create(
#                 name=f"Product {i}",
#                 price=(i + 1) * 50 * 100,
#                 amount_type=f'{i + 1} kg',
#                 description=f'Product {i} description',
#                 available=1000,
#                 discount=i * 10,
#                 store_id=cls.store.id,
#                 category_id=cls.category.id
#             )
#         cls.user = User.objects.create(phone_number='+998901234567', password='root', is_verified=True)

#     def setUp(self):
#         self.client.force_authenticate(user=self.user)
#         self.data = {
#             "type": "D",
#             "products": [
#                 {"product": random.randint(Product.objects.first().id, Product.objects.last().id),
#                  "quantity": random.randint(1, 10)},
#                 {"product": random.randint(Product.objects.first().id, Product.objects.last().id),
#                  "quantity": random.randint(1, 10)}
#             ]
#         }
#         self.invalid_data = {
#             "type": "D",
#             "products": [{"product": random.randint(0, 10)},
#                          {"product": random.randint(0, 10), "quantity": random.randint(1, 10)}],
#         }
#         self.invalid_data2 = {
#             "type": "D",
#             "products": [{"quantity": random.randint(1, 10)},
#                          {"product": random.randint(0, 10), "quantity": random.randint(1, 10)}],
#         }

#     def test_order_creation(self):
#         response = self.client.post(reverse('order-create'), format='json', data=self.data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         self.assertEqual(OrderItem.objects.filter(order_id=response.data['result']['id']).count(),
#                          len(self.data.get('products')))

#     def test_order_creation_invalid_data(self):
#         response = self.client.post(reverse('order-create'), format='json', data=self.invalid_data)
#         with open('apps/store/tests/quantity_required.json') as f:
#             quantity_required_data = json.load(f)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data, quantity_required_data)

#     def test_order_creation_invalid_data_no_product(self):
#         response = self.client.post(reverse('order-create'), format='json', data=self.invalid_data2)
#         with open('apps/store/tests/product_required.json') as f:
#             product_required_data = json.load(f)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertEqual(response.data, product_required_data)

#     def test_order_creation_no_authenticate(self):
#         self.client.force_authenticate(user=None)
#         response = self.client.post(reverse('order-create'), format='json', data=self.data)
#         self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

#     def test_order_creation_promocode(self):
#         self.data['promocode'] = self.promocode.promocode
#         response = self.client.post(reverse('order-create'), format='json', data=self.data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         self.assertEqual(response.data['result']['total_price'], 0.0)

#     def test_order_creation_invalid_promocode(self):
#         self.data['promocode'] = 'C74MUTHPCO'
#         response = self.client.post(reverse('order-create'), format='json', data=self.data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         self.assertNotEquals(response.data['result']['total_price'], 0)

#     @classmethod
#     def tearDownClass(cls):
#         Product.objects.all().delete()
#         cls.store.delete()
#         cls.category.delete()
#         cls.promocode.delete()
#         cls.user.delete()
#         super().tearDownClass()
