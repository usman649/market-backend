# import json
# import random

# from django.urls import reverse
# from rest_framework import status
# from rest_framework.test import APITestCase

# from ..models import Product, Store, Category


# class ProductsTest(APITestCase):
#     def setUp(self):
#         self.store = Store.objects.create(legal_name="Test Store", description="Test Store",
#                                           logo='media/store/download_1.jpg')
#         self.store.save()
#         self.category = Category.objects.create(name='Test Category')
#         for i in range(100):
#             self.product = Product.objects.create(name=f"Product {i}", price=i + 50 * 100, amount_type=f'{i + 1} kg',
#                                                   description='Product description',
#                                                   available=i + 20 * 10, discount=random.randint(10, 100),
#                                                   store_id=self.store.id, category_id=self.category.id)
#             self.product.save()
#         self.params = {'page': 10, 'size': 20}
#         self.filter_name = {'q': 'od'}
#         self.all_filter = Product.objects.all()

#     def test_get_products(self):
#         response = self.client.get(reverse('product-list'), format='json', data=self.params)
#         self.assertEqual(len(response.data['result']['content']), self.params['size'])
#         self.assertEqual(response.status_code, status.HTTP_200_OK)

#     def test_filter_product_name(self):
#         response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_name)
#         self.assertEqual(response.data['result']['totalElements'],
#                          Product.objects.filter(name__icontains=self.filter_name['q']).count())
#         self.assertEqual(response.status_code, status.HTTP_200_OK)

#     # def test_filter_product_prise_range_error(self):
#     #     response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_range)
#     #     self.assertNotEqual(response.data['result']['totalElements'],
#     #                         Product.objects.filter(price__range=(
#     #                             self.filter_range['min_price'], self.filter_range['max_price'])).count())
#     #     self.assertEqual(response.status_code, status.HTTP_200_OK)
#     #
#     # def test_filter_product_prise_range(self):
#     #     response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_range)
#     #     self.assertEqual(response.data['result']['totalElements'],
#     #                      Product.objects.filter(discount_price__range=(
#     #                          self.filter_range['min_price'], self.filter_range['max_price'])).count())
#     #     self.assertEqual(response.status_code, status.HTTP_200_OK)
#     #
#     # def test_filter_product_rating(self):
#     #     with open('apps/store/tests/response.json') as f:
#     #         expected_data = json.load(f)
#     #         # print(f)
#     #         # print('='*30)
#     #         # print(expected_data)
#     #         # print('=' * 30)
#     #     response = self.client.post(reverse('product-filter-list'), format='json', data=self.filter_rating)
#     #     # print(json.dumps(response.data))
#     #     self.assertEqual(response.data['result']['totalElements'],
#     #                      Product.objects.filter(rating__gte=self.filter_rating['rating__gte']).count())
#     #     self.assertEqual(json.dumps(response.data), expected_data)
#     #     self.assertEqual(response.status_code, status.HTTP_200_OK)
