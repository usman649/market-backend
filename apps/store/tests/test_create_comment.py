# import random
# from django.urls import reverse
# from rest_framework import status
# from apps.authentication.models import User
# from rest_framework.test import APITestCase
# from django.test.client import encode_multipart
# from apps.store.models import Product, Category, Store


# class TestCreateComment(APITestCase):
#     def setUp(self):
#         self.user = User.objects.create(full_name='username', phone_number='+98949170242', gender='M',
#                                         password='password')
#         self.client.force_authenticate(user=self.user)

#         self.content_type = 'multipart/form-data; boundary=BoUnDaRyStRiNg'

#         self.store = Store.objects.create(
#             legal_name="Test Store-name", description="Test Good description", logo='media/store/download_1.jpg'
#         )
#         self.store.save()

#         self.category = Category.objects.create(name='Test Category')

#         for i in range(10):
#             self.product = Product.objects.create(
#                 name=f"Product {i}", price=i + 50 * 10,
#                 amount_type=f'{i + 1} kg', description='Product description',
#                 available=i + 2 * 10, discount=random.randint(10, 100),
#                 store_id=self.store.id, category_id=self.category.id,
#                 rating=5,
#                 rating_count=1
#             )
#             self.product.save()
#         self.product_id = Product.objects.first()

#         self.fileFp = open('apps/store/tests/test_media/produc.jpg', 'rb')
#         self.fileFp2 = open('apps/store/tests/test_media/p1.jpg', 'rb')
#         self.comment = {
#             "name": "salom",
#             "product_id": self.product_id.id,
#             "rating": 5,
#             "comment": "string",
#             "images": [
#                 self.fileFp,
#                 self.fileFp2
#             ]
#         }

#     def create_comment(self):
#         return self.client.post(
#             path=reverse('create_comment'),
#             data=encode_multipart(boundary='BoUnDaRyStRiNg', data=self.comment),
#             content_type=self.content_type
#         )

#     def test_create_without_user(self):
#         self.client.force_authenticate(user=None)
#         result = self.create_comment()
#         self.assertEqual(result.status_code, status.HTTP_401_UNAUTHORIZED)

#     def test_create_valid_data(self):
#         result = self.create_comment()
#         self.assertEqual(result.status_code, status.HTTP_201_CREATED)

#     def test_create_invalid_rating(self):
#         self.comment['rating'] = 6
#         result = self.create_comment()
#         self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)

#     def test_create_check_comment(self):
#         self.comment['comment'] = 'Good!'
#         result = self.create_comment()
#         self.assertEqual(first=result.data.get('result').get('comment'), second='Good!')

#     def test_create_check_rating(self):
#         old_rating = Product.objects.filter(id=Product.objects.last().id).first().rating

#         self.comment['rating'] = 4
#         result = self.create_comment()

#         self.assertEqual(result.status_code, status.HTTP_201_CREATED)

#         self.comment['rating'] = 2
#         result = self.create_comment()

#         self.assertEqual(result.status_code, status.HTTP_201_CREATED)

#         then_rating = Product.objects.filter(id=Product.objects.last().id).first().rating
#         then_rating_count = Product.objects.filter(id=Product.objects.last().id).first().rating_count

#         self.assertEqual(
#             round((float(old_rating) + 4 + 2) / 3, ndigits=1), round((then_rating + 4 + 2) / 3, ndigits=1)
#         )

#     def test_create_rating_zero(self):
#         self.comment['rating'] = 0
#         result = self.create_comment()

#         self.assertEqual(result.status_code, status.HTTP_201_CREATED)

#         then_rating = Product.objects.filter(id=self.product_id.id).first().rating
#         then_rating_count = Product.objects.filter(id=self.product_id.id).first().rating_count
#         self.assertEqual((then_rating, then_rating_count), (5, 1))

#     def test_create_rating_negative(self):
#         self.comment['rating'] = -3
#         result = self.create_comment()

#         self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)
