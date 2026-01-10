import numpy as np
from django.db.models import Q, F

from datetime import datetime
from django.contrib.postgres.search import TrigramSimilarity
from django.db.models import Q, F, Sum, Count
from django.core.paginator import Paginator
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from collections import defaultdict
from .models import Product, OrderItem, Order, CommentImage, Category, BasicProduct
from .repository.get_comments import get_comments
from .repository.get_discounts import get_discounts
from .repository.get_popular_products import get_popular_products
from .repository.get_product import get_product
from .repository.get_product_by_discount import get_product_by_discount
from .repository.get_orders import get_orders_list
from .serializers import (
    # StoreSerializer,
    ProductSerializer,
    ProductDetailSerializer,
    ProductFilterSerializer,
    OrderSerializer,
    CommentSerializer,
    CreatedOrderSerializer,
    CommentCreateSerializer,
    CategorySerializer,
    OrderDetailSerializer,
    PromoCodeSerializer,
    ProductMustViewSerializer,
    OrderInfoSerializer
)
from .shipping.models import ShippingAddress
from .utils import price_with_discount_promocode, haversine, check_product_by_quantity, \
    product_ordering, search_similar_product
from apps.payment.utils import send_telegram_message
from django.conf import settings


class CategoryViewSet(viewsets.ViewSet):

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('q', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ],
        responses={200: CategorySerializer(many=True)},
        tags=['Category']
    )
    def get_all_categories(self, request):
        query = request.GET.get('q')
        size = request.GET.get('size', None)
        size = int(size) if size and size.isdigit() and int(size) > 0 else None
        if query == 'popular':
            categories = Category.objects.filter(is_popular=True)[:size]
        else:
            categories = Category.objects.all()[:size]
        serializer = CategorySerializer(categories, many=True, context={'request': request})
        return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK)


# class StoreViewSet(ViewSet):
#     @swagger_auto_schema(
#         responses={200: StoreSerializer()},
#         tags=['Store']
#     )
#     def list(self, request):
#         stores = Store.objects.all()
#         serializer = StoreSerializer(stores, many=True, context={'request': request})
#         return Response({"result": serializer.data, 'ok': True}, status=status.HTTP_200_OK)

#     @swagger_auto_schema(
#         responses={200: 'result'},
#         tags=['Store']
#     )
#     def get_all_store(self, request):
#         stores = Store.objects.all().values('id', 'brand_name').order_by('brand_name')

#         store_data = defaultdict(list)
#         for store in stores:
#             store_data[store['brand_name'][0].upper()].append(store)

#         formatted_result = [{"letter": key, "stores": stores} for key, stores in sorted(store_data.items())]

#         return Response({"result": formatted_result, 'ok': True}, status=status.HTTP_200_OK)

#     @swagger_auto_schema(
#         responses={200: StoreRetrieveSerializer()},
#         tags=['Store']
#     )
#     def retrieve(self, request, pk):
#         store = Store.objects.filter(pk=pk).first()
#         serializer = StoreRetrieveSerializer(store, context={'request': request})
#         return Response({"result": serializer.data, 'ok': True}, status=status.HTTP_200_OK)

#     @swagger_auto_schema(
#         manual_parameters=[
#             openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
#             openapi.Parameter('location_id', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
#             openapi.Parameter('latitude', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
#             openapi.Parameter('longitude', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING)
#         ],
#         responses={200: StoreSerializer(many=True)},
#         tags=['Store']
#     )
#     def get_stores_nearby(self, request):
#         size = request.query_params.get('size', 5)
#         location_id = request.query_params.get('location_id', None)
#         latitude = request.query_params.get('latitude', None)
#         longitude = request.query_params.get('longitude', None)
#         data = []
#         if location_id:
#             shipping_address = ShippingAddress.objects.filter(id=location_id).first()
#             if not shipping_address:
#                 return Response({'result': '', 'error': 'No shipping address found', 'ok': False},
#                                 status=status.HTTP_400_BAD_REQUEST)
#             nearby_stores = Store.objects.annotate(
#                 distance=(F('latitude') - shipping_address.latitude) ** 2.0 + (
#                         F('longitude') - shipping_address.longitude) ** 2.0).order_by(
#                 'distance')
#             for store in StoreSerializer(nearby_stores, many=True, context={"request": request}).data:
#                 distance = haversine(store['latitude'], store['longitude'], shipping_address.latitude,
#                                      shipping_address.longitude)
#                 store['distance'] = round(distance, 2)
#                 if store['free_shipping_distance'] != 0 and store['free_shipping_distance'] >= distance:
#                     store['flag'] = 'free_ship'
#                 else:
#                     store['flag'] = None
#                 data.append(store)
#             data_sorted_by_distance = sorted(data, key=lambda x: x['distance'])[:int(size)]
#             return Response({'result': data_sorted_by_distance, 'ok': True},
#                             status=status.HTTP_200_OK)
#         if longitude and latitude:
#             nearby_stores_ids = Store.objects.annotate(
#                 distance=(F('latitude') - float(latitude)) ** 2.0 + (
#                         F('longitude') - float(longitude)) ** 2.0).order_by('distance')
#             nearby_stores = StoreSerializer(nearby_stores_ids, many=True, context={"request": request}).data
#             for store in nearby_stores:
#                 distance = haversine(store['latitude'], store['longitude'], float(latitude), float(longitude))
#                 store['distance'] = round(distance, 2)
#                 if store['free_shipping_distance'] != 0 and store['free_shipping_distance'] >= distance:
#                     store['flag'] = 'free_ship'
#                 else:
#                     store['flag'] = None
#                 data.append(store)
#             data_sorted_by_distance = sorted(data, key=lambda x: x['distance'])[:int(size)]
#             return Response({'result': data_sorted_by_distance, 'ok': True},
#                             status=status.HTTP_200_OK)
#         return Response({'result': '', 'error': 'Invalid parameters', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)


class ProductViewSet(ViewSet):
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('q', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ],
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def list(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        query = request.query_params.get('q', None)

        if not str(page).isdigit() or not str(size).isdigit():
            return Response({'response': "", 'error': 'Parameter error', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

        if query:
            products_qs = Product.objects.annotate(
                similarity=TrigramSimilarity('name', query)
            ).filter(similarity__gte=0.08, is_active=True, product__is_verified=True)

            product_ids = list(products_qs.values_list('id', flat=True))
            filters = Q(id__in=product_ids)

            products = get_product(
                context={"request": request},
                page=int(page),
                filters=filters,
                page_size=int(size)
            )
        else:
            products = get_product(
                context={"request": request},
                page=int(page),
                page_size=int(size)
            )

        return Response({"result": products, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('sort', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ],
        request_body=ProductFilterSerializer(),
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def filter_(self, request):
        sort = request.GET.get('sort')
        serializer = ProductFilterSerializer(data=request.data, context={'request':request})
        serializer.is_valid(raise_exception=True)
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        product_name = None
        if not str(page).isdigit() or not str(size).isdigit():
            return Response({'response': "", 'error': 'Parameter error', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        filters = {}
        comments = serializer.validated_data.get('comments')
        if comments:
            filters['product_comments__isnull'] = False
        available = serializer.validated_data.get('available')
        if available:
            filters['available__gt'] = 0
        q = serializer.validated_data.get('q')
        if q:
            product_name = Q(name_uz__icontains=q) | Q(name_ru__icontains=q)

        category = serializer.validated_data.get('category')
        if category:
            filters['category_id'] = category

        min_price = serializer.validated_data.get('min_price')
        max_price = serializer.validated_data.get('max_price')
        if min_price is not None and max_price is not None:
            filters['discount_price__range'] = (min_price, max_price)

        rating = serializer.validated_data.get('rating')
        if rating is not None:
            filters['rating__gte'] = rating

        discount = serializer.validated_data.get('discount')
        if discount is not None:
            filters['discount__gte'] = discount
        free_shipping = serializer.validated_data.get('free_shipping')
        if free_shipping is not None:
            filters['free_shipping'] = free_shipping

        pickup = serializer.validated_data.get('pickup')
        if pickup is not None:
            filters['pickup'] = serializer.validated_data.get('pickup')

        # around_the_clock = serializer.validated_data.get('around_the_clock')
        # if around_the_clock is not None:
        #     filters['store__around_the_clock'] = serializer.validated_data.get('around_the_clock')
        # store = serializer.validated_data.get('store')
        # if store is not None:
        #     filters['store__id__in'] = store
        # longitude = serializer.validated_data.get('longitude', None)
        # latitude = serializer.validated_data.get('latitude', None)
        # distance = serializer.validated_data.get('distance', 2)
        # if longitude and latitude and distance:
        #     nearby_stores_ids = find_nearby_stores(latitude, longitude, distance)
        #     # if nearby_stores_ids is None:
        #     #     return Response({'result': {'content': []}, 'ok': True}, status=status.HTTP_200_OK)
        #     filters['store_id__in'] = nearby_stores_ids
        products = get_product(page=int(page), filters=filters, context={"request": request}, page_size=int(size),
                               sort=sort, product_name=product_name)
        return Response({"result": products, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: ProductSerializer()},
        tags=['Product']
    )
    def retrieve(self, request, pk):
        product = Product.objects.filter(pk=pk).first()
        serializer = ProductDetailSerializer(product, context={"request": request})
        product.view_count += 1
        product.product.view_count += 1
        product.product.save(update_fields=['view_count'])
        product.save(update_fields=['view_count'])

        return Response({"result": serializer.data, "ok": True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('q', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ],
        operation_summary="Filter Products by Name",
        operation_description="This endpoint filters products by their name and brand name.",
        responses={200: "OK - Successful response"},
        tags=['Store']
    )
    def filter_products_name(self, request):
        queryset = request.query_params.get('q')

        products = BasicProduct.objects.annotate(similarity_uz=TrigramSimilarity('name_uz', queryset)).filter(
            Q(similarity_uz__gte=0.06)).order_by('-similarity_uz').values_list('name_uz', flat=True)[:10]

        products_ru = BasicProduct.objects.annotate(similarity_ru=TrigramSimilarity('name_ru', queryset)).filter(
            Q(similarity_ru__gte=0.06)).order_by('-similarity_ru').values_list('name_ru', flat=True)[:10]
        combined_products = list(set(products_ru).union(set(products)))
        return Response({"result": combined_products[:10], 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: ProductSerializer()},
        tags=['Product']
    )
    def get_same_product(self, request, pk):
        product = Product.objects.filter(pk=pk).first()
        products = Product.objects.filter(product_id=product.product.id)
        serializer = ProductSerializer(products, context={"request": request}, many=True)
        return Response({"result": serializer.data, "ok": True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=CommentCreateSerializer(),
        responses={201: openapi.Response(description='Comment created')},
        tags=['Product']
    )
    def create_comment(self, request):
        data = request.data.copy()
        files = request.FILES.getlist('images')  # Fetching uploaded images if any
        user = request.user

        # Check if product_id is provided
        if 'product_id' not in data:
            return Response(
                data={'result': '', 'error': 'Product id not sent', 'ok': False},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate rating value
        rating = int(data.get('rating', 0))  # Default to 0 if rating is not provided
        if rating > 5 or rating < 0:
            return Response(
                data={'result': '', 'error': 'The rating cannot be less than zero or greater than five', 'ok': False},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if the product exists
        product_id = data.get('product_id')
        product = Product.objects.filter(id=product_id).first()
        if not product:
            return Response(
                data={'result': '', 'error': 'This product is not available', 'ok': False},
                status=status.HTTP_400_BAD_REQUEST
            )
        if Product.objects.filter(id=product_id, product_comments__user_id=user.id).exists():
            return Response({'result': '', 'error': 'The user has already left a comment', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        data['user'] = user.id
        data['product'] = product_id
        serializer = CommentSerializer(data=data, context={'request': request})
        if serializer.is_valid():
            comment_instance = serializer.save()

            if rating != 0:
                new_rating = round(
                    (product.rating * product.rating_count + rating) / (product.rating_count + 1),
                    ndigits=1
                )
                product.rating_count += 1
                product.rating = new_rating
                product.save(update_fields=['rating_count', 'rating'])
                # store = product.store
                # new_rating_store = round(
                #     (store.rating * store.rating_count + rating) / (store.rating_count + 1),
                #     ndigits=1)
                # store.rating_count += 1
                # store.rating = new_rating_store
                # store.save(update_fields=['rating_count', 'rating'])

            if files:
                for file in files:
                    comment_image = CommentImage.objects.create(image=file, comment=comment_instance)
                    comment_image.save()

            return Response({"result": serializer.data, "ok": True}, status=status.HTTP_201_CREATED)
        else:
            return Response({"result": '', "error": serializer.errors, 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['product_ids'],
            properties={
                'product_ids': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_INTEGER
                    ),
                    description='Products ids'
                )
            }
        ),
        responses={200: openapi.Response('Products successful feature or canceled')},
        tags=['Product']
    )
    def featured_add_or_update(self, request):
        data = request.data
        user = request.user
        product_ids = data['product_ids']
        if not product_ids:
            return Response({"result": '', 'error': 'No product_ids', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)
        if user.toggle_featured_products(product_ids):
            return Response({"result": "Products successful feature or canceled", 'ok': True},
                            status=status.HTTP_200_OK)
        else:
            return Response({"result": '', 'error': 'Products not featured', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def get_featured_products(self, request):
        user = request.user
        products = Product.objects.filter(featured=user)
        serializer = ProductSerializer(products, many=True, context={'request': request})
        return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ],
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def get_discount_product(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        products = get_product_by_discount(context={"request": request}, page=int(page), page_size=int(size))
        return Response({"result": products, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ],
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def get_popular_products(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        products = get_popular_products(context={"request": request}, page=int(page), page_size=int(size))
        return Response({"result": products, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('location_id', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('latitude', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('longitude', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING)
        ],
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def get_products_nearby(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        location_id = request.query_params.get('location_id', None)
        latitude = request.query_params.get('latitude', None)
        longitude = request.query_params.get('longitude', None)

        if location_id:
            shipping_address = ShippingAddress.objects.filter(id=location_id).first()
            if not shipping_address:
                return Response({'result': '', 'error': 'No shipping address found', 'ok': False},
                                status=status.HTTP_400_BAD_REQUEST)
            nearby_stores_ids = Store.objects.annotate(
                distance=(F('latitude') - float(shipping_address.latitude)) ** 2.0 + (
                        F('longitude') - float(shipping_address.longitude)) ** 2.0).values_list('id').order_by(
                'distance')[:5]
            query = {'store_id__in': nearby_stores_ids}
            nearby_products = get_product(context={'request': request}, filters=query, page=int(page),
                                          page_size=int(size))
            return Response({'result': nearby_products, 'ok': True}, status=status.HTTP_200_OK)
        else:
            if longitude and latitude:
                nearby_stores_ids = Store.objects.annotate(
                    distance=(F('latitude') - float(latitude)) ** 2.0 + (
                            F('longitude') - float(longitude)) ** 2.0).values_list('id').order_by('distance')[:5]
                query = {'store_id__in': nearby_stores_ids}
                nearby_products = get_product(context={'request': request}, filters=query, page=int(page),
                                              page_size=int(size))
                return Response({'result': nearby_products, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="page number", type=openapi.TYPE_INTEGER),
            openapi.Parameter('size', openapi.IN_QUERY, description="page number", type=openapi.TYPE_INTEGER),
            openapi.Parameter('rating', openapi.IN_QUERY, description="rating filter number",
                              type=openapi.TYPE_INTEGER),
            openapi.Parameter('image', openapi.IN_QUERY, description="to filter the presence or absence of an image",
                              type=openapi.TYPE_BOOLEAN),
        ],
        tags=['Product']
    )
    def get_comments(self, request, pk):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        rating = request.query_params.get('rating', None)
        image = request.query_params.get('image', None)
        if not str(page).isdigit() or not str(size).isdigit() or (rating is not None and not str(rating).isdigit()):
            return Response({'response': "", 'error': 'Parameter error', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        comments = get_comments(context={'request': request}, page=int(page), size=int(size), product_id=pk,
                                rating=rating, image=image)
        return Response({'result': comments, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['products'],
            properties={
                'products': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'id': openapi.Schema(type=openapi.TYPE_INTEGER),
                            'count': openapi.Schema(type=openapi.TYPE_INTEGER),
                        },
                        required=['id', 'count']
                    ),
                    description='List of products with their IDs and counts'
                )
            },
        ),
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def check_products_availability(self, request):
        data = request.data
        data_new = []
        ids = list(map(lambda product_id: product_id['id'], data['products']))
        if data['products']:
            products = Product.objects.filter(id__in=ids, is_active=True)
            for prod in data['products']:
                product = products.filter(id=prod['id']).first()
                product = ProductSerializer(product, context={"request": request}).data
                product['count'] = prod['count']
                data_new.append(product)
            return Response({'result': data_new, 'ok': True}, status=status.HTTP_200_OK)
        else:
            return Response({'result': '', 'error': 'No products found', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=['Product']
    )
    def most_viewed_products(self, request):
        products = BasicProduct.objects.filter(is_verified=True).order_by('-view_count')[:5]
        serializer = ProductMustViewSerializer(products, context={'request': request}, many=True).data
        serializer = list(map(lambda product: product.get('name'), serializer))
        return Response(
            data={'result': serializer, 'ok': True}, status=status.HTTP_200_OK
        )


class CheckPromoCodeView(ViewSet):
    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'promo_code': openapi.Schema(type=openapi.TYPE_STRING,
                                             description='Promo code for the'),
            },
            required=['promo_code'],
        ),
        responses={200: openapi.Response(description='Active promo code')},
        tags=['Product']
    )
    def check_promo_code(self, request):
        promo_code = request.data.get('promo_code')
        if promo_code is not None:
            promo_code = price_with_discount_promocode(promo_code)
            if not promo_code['ok']:
                return Response({'result': '', 'error': promo_code['response'], 'ok': False},
                                status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({'result': PromoCodeSerializer(promo_code["data"], context={"request": request}).data, 'ok': True},
                                status=status.HTTP_200_OK)


class OrderViewSet(ViewSet):
    @swagger_auto_schema(
        request_body=CreatedOrderSerializer(),
        responses={201: OrderSerializer()},
        tags=['Order']

    )
    def create(self, request):
        data = request.data
        user = request.user
        serializer_data = CreatedOrderSerializer(data=data, context={"request": request})
        if not serializer_data.is_valid():
            return Response({'result': '', "error": serializer_data.errors, 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        serializer_data.validated_data['user'] = user.id
        if serializer_data.validated_data.get('payment_method') == 'cash':
            serializer_data.validated_data['status'] = 2

        promocode = serializer_data.validated_data.get('promocode' or None)
        serializer = OrderSerializer(data=serializer_data.validated_data, context={"request": request})
        if not serializer.is_valid():
            return Response({'result': '', "error": serializer_data.errors, 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        if check_product_by_quantity(serializer_data.validated_data['products']) is False:
            return Response({'result': '',
                             "error": 'The product quantity is less than the requested quantity or '
                                      'the product is not available.', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)
        order = serializer.save()
        order_items = []
        total_price = 0
        sale_price = 0
        for product in serializer_data.validated_data['products']:
            product_ordering_error = product_ordering(product.get('product'), product.get('quantity'))
            if isinstance(product_ordering_error, dict) and 'error' in product_ordering_error:
                return Response({'result': '', 'error': product_ordering_error['error'], 'ok': False},
                                status=status.HTTP_400_BAD_REQUEST)
            order_items.append(OrderItem(order=order, product_id=product_ordering_error['product_id'],
                                         price=product_ordering_error['price'],
                                         discount_price=product_ordering_error['discount_price'],
                                         quantity=product.get('quantity')))
            sale_price += product_ordering_error['sale_price']
            total_price += product_ordering_error['total_price']
        OrderItem.objects.bulk_create(order_items)
        if promocode:
            promo_code_and_prise = price_with_discount_promocode(promocode, total_price)
            if promo_code_and_prise['ok']:
                order.total_price = promo_code_and_prise['response']
                order.promo_code = promo_code_and_prise['data']
                order.sale_price = sale_price
                order.sale_price_promo_code = total_price - promo_code_and_prise['response']
                order.save(update_fields=['total_price', 'sale_price', 'promo_code', 'sale_price_promo_code'])
                return Response({'result': serializer.data, 'ok': True, }, status=status.HTTP_201_CREATED)
        order.total_price = total_price
        order.sale_price = sale_price
        order.save(update_fields=['total_price', 'sale_price'])
        address = order.user.user_shipping_address.filter(main_address=True).first()
        location_link = (
            f"https://yandex.com/maps/?ll={address.longitude},{address.latitude}"
            f"&z=17&pt={address.longitude},{address.latitude},pm2rdm"
        )
        message = (
            f"💸 <b>Новый заказ!</b>\n\n"
            f"🧾 Заказ №{order.id}\n"
            f"💰 Сумма: {order.total_price if order.total_price else '0'} сум\n"
            f"💳 Метод оплаты: {order.payment_method if order.payment_method else 'Нет данных'}\n"
            f"👤 Полное имя покупателя: {order.full_name if order.full_name else 'Гость'}\n"
            f"📱 Номер телефона покупателя: {order.phone_number if order.phone_number else 'Нет номера'}\n"
            f"🔗 <a href='{settings.DOMAIN}admin/store/order/{order.id}/change/'>Открыть в админке</a>\n"
            f"📍 Локация: {address or 'Адрес не найден'}\n"
            f"📍 Локация на карте: <a href='{location_link}'>Открыть на карте</a>"
        )
        send_telegram_message(message)
        return Response({'result': serializer.data, 'ok': True, }, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        responses={200: OrderSerializer()},
        tags=['Order']
    )
    def canceled(self, request, pk):
        order = Order.objects.filter(id=pk, user__id=request.user.id).first()
        if not order:
            return Response({'result': '', 'error': 'Order not found', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        if order.status == 0 or (order.status == 2 and order.payment_method == 'cash'):
            order.status = 8
            order.save(update_fields=['status'])
            return Response({'result': OrderSerializer(order, context={"request": request}).data, 'ok': True}, status=status.HTTP_200_OK)
        return Response({'result': '', 'error': "The order cannot be cancelled ", 'ok': False},
                        status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        responses={200: OrderDetailSerializer()},
        tags=['Order']
    )
    def get_order_item(self, request, pk):
        order = Order.objects.filter(id=pk, user_id=request.user.id).first()
        if order:
            serializer = OrderDetailSerializer(order, context={"request": request})
            return Response(
                data={'response': serializer.data, 'ok': True}, status=status.HTTP_200_OK
            )
        return Response(
            data={'response': 'Order not found', 'ok': False}, status=status.HTTP_400_BAD_REQUEST
        )

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('q', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER)
        ],
        responses={200: OrderDetailSerializer()},
        tags=['Order']
    )
    def get_order_list(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 20)
        q = request.GET.get('q', None)
        if not str(page).isdigit() or not str(size).isdigit() or not str(q).isnumeric() and q is not None:
            return Response({'response': "", 'error': 'Parameter error', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        order_list = get_orders_list(context={'request': request}, page=page, size=size, q=q)
        return Response(
            data={'response': order_list, 'ok': True}, status=status.HTTP_200_OK
        )

    @swagger_auto_schema(
        responses={200: OrderDetailSerializer()},
        tags=['Order']
    )
    def get_last_order(self, request):
        orders = Order.objects.filter(user=request.user).order_by('-created_at').first()
        if orders:
            serializer = OrderDetailSerializer(orders, context={"request": request})
            return Response({'response': serializer.data, 'ok': True}, status=status.HTTP_200_OK)
        else:
            return Response({'response': '', 'error': 'Order not found', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary='Show Discounts',
        operation_description='Show Discounts Information',
        responses={200: OrderInfoSerializer(), 404: 'Discounts not found'},
        tags=['Order'],
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
        ]

    )
    def sales_info(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 4)
        today = datetime.now().today()
        orders = Order.objects.filter(user_id=request.user.id, status__range=[1, 7]).aggregate(
            Sum('sale_price'), Sum('sale_price_promo_code')
        )

        if orders['sale_price__sum'] or orders['sale_price_promo_code__sum']:
            discounts_mbg = orders['sale_price__sum']
            discounts_mbg_promo = orders['sale_price_promo_code__sum']

            orders_month_calculate = Order.objects.filter(user_id=request.user.id, created_at__year=today.year,
                                                          created_at__month=today.month,
                                                          status__range=[1, 7]).aggregate(
                Count('id'),
                Sum('sale_price'),
                Sum('sale_price_promo_code')
            )

            order_amount = orders_month_calculate['id__count']
            discounts_mbg_month = orders_month_calculate['sale_price__sum'] + orders_month_calculate[
                'sale_price_promo_code__sum']

            products = get_discounts(context={"request": request}, page=int(page), page_size=int(size))

            return Response(data={'response': products,
                                  'discounts_mbg': discounts_mbg,
                                  'discounts_mbg_promo': discounts_mbg_promo,
                                  'discounts_mbg_month': discounts_mbg_month,
                                  'order_amount': order_amount,
                                  'ok': True}, status=status.HTTP_200_OK)

        return Response(data={'result': 0, 'ok': True}, status=status.HTTP_200_OK)


class AddProduct(ViewSet):
    @swagger_auto_schema(
        operation_summary='Add Product for telegram bot',
        operation_description='Add Product Information',
        tags=['AddProduct']
    )
    def add_product(self, request):
        import os
        from django.core.files.storage import FileSystemStorage
        # from .models import Store
        from .utils import create_product_for_xlsx, create_base_product_for_xlsx

        type_ = request.data.get('type')
        if not type_ or type_ not in ('product', 'base_product'):
            Response(
                data={'response': '', 'error': 'Type not found', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

        # store = Store.objects.filter(telegram_id=request.data.get('telegram_id')).first()
        # if not store:
        #     return Response(
        #         data={'response': '', 'error': 'Store not found', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

        file = request.FILES['file']
        os.makedirs(name='./media/xlsx_products/', exist_ok=True)
        fs = FileSystemStorage(location='./media/xlsx_products/')
        if file.name in os.listdir('./media/xlsx_products/'):
            os.remove('./media/xlsx_products/' + file.name)
        fs.save(file.name, file)

        result = None
        if type_ == 'product':
            result = create_product_for_xlsx(file.name)
        elif type_ == 'base_product':
            result = create_base_product_for_xlsx(file.name)

        if not result:
            return Response(data={'result': '', 'error': 'Product not created', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

        return Response(data={'result': 'Mahsulotlar muvaffaqiyatli yuklandi'}, status=status.HTTP_200_OK)