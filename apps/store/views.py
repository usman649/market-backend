from datetime import datetime,date
from django.contrib.postgres.search import TrigramSimilarity
from django.db.models import Q, F, Sum, Count,FloatField
from django.db.models.functions import Cast,ExtractDay
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from apps.authentication.models import User
import calendar
from .models import (
    Product,
    OrderItem,
    Order,
    CommentImage,
    Category,
    BasicProduct,
    PromoCode,
    PromoCodeUsage,
    PromoCodeRule
)
from .repository.get_comments import get_comments
from .repository.get_discounts import get_discounts
from .repository.get_popular_products import get_popular_products
from .repository.get_product import get_product
from .repository.get_product_by_discount import get_product_by_discount
from .repository.get_orders import get_orders_list, get_all_orders_service
from .repository.get_user_order import get_user_order_list
from .repository.get_promo_code import get_promo_code_usage_list, get_promo_code_rule_list
from .repository.get_category import get_category_detailed, get_category_list
from .serializers import (
    ProductSerializer,
    ProductDetailSerializer,
    ProductFilterSerializer,
    OrderSerializer,
    CommentSerializer,
    CreatedOrderSerializer,
    CommentCreateSerializer,
    CategorySerializer,
    OrderDetailSerializer,
    PromoCodeCreateSerializer,
    PromoCodeDetailSerializer,
    PromoCodeUpdateSerializer,
    PromoCodeSerializer,
    ProductMustViewSerializer,
    OrderInfoSerializer,
    OrdersTotalSerializer,
    BasicProductCreateSerializer,
    ProductCreateSerializer,
    ProductUpdateSerializer,
    UserLastOrderSerializer,
    PromoCodeRuleSerializer,
    CategoryStatisticsSerializer,
    CategoryDateSerializer,
    CategoryCountSerializer, DashboardResultSerializer

)
from .shipping.models import ShippingAddress
from .utils import price_with_discount_promocode, check_product_by_quantity, \
    product_ordering, get_percent_diff, get_ranges
from apps.payment.utils import send_telegram_message
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import permission_classes
from django.db.models.functions import TruncDate
import calendar
from calendar import monthrange
from datetime import date, timedelta


class CategoryViewSet(viewsets.ViewSet):
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description="Query string",
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='q',
                in_=openapi.IN_QUERY,
                description="Query string",
                type=openapi.TYPE_STRING
            ),
            openapi.Parameter(
                name="product_count",
                in_=openapi.IN_QUERY,
                description="Product count",
                enum=["asc", "desc"],
                type=openapi.TYPE_STRING

            ),
        ],
        responses={200: CategorySerializer(many=True)},
        tags=['Category'],
    )
    def get_all_categories(self, request):
        query = request.GET.get('q')
        size = request.GET.get('size', None)
        product_count = request.query_params.get('product_count', None)
        size = int(size) if size and size.isdigit() and int(size) > 0 else None
        if query == 'popular':
            categories = Category.objects.filter(is_popular=True)[:size]
        else:
            categories = Category.objects.all()[:size]

        categories = categories.annotate(
            product_count=Count('products_categories'),
        )
        if product_count == "asc":
            categories = categories.order_by("product_count")
        elif product_count == "desc":
            categories = categories.order_by("-product_count")

        serializer = CategorySerializer(categories, many=True, context={'request': request})
        return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=CategorySerializer(),
        responses={200: CategorySerializer(many=True)},
        tags=['Category'],
    )
    def post(self, request):
        serializer = CategorySerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: CategorySerializer()},
        tags=["Category"],

    )
    def delete(self, request, pk):
        category = Category.objects.filter(id=pk).first()
        if category:
            category.delete()
            return Response({'result': True, 'ok': True}, status=status.HTTP_200_OK)
        return Response({'error': 'Category not found'}, status=status.HTTP_404_NOT_FOUND)

    @swagger_auto_schema(
        request_body=CategorySerializer(),
        responses={200: CategorySerializer()},
        tags=["Category"],
    )
    def patch(self, request, pk):
        category = Category.objects.filter(id=pk).first()
        if not category:
            return Response({'error': 'Category not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = CategorySerializer(category, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(data=serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: CategoryDateSerializer(many=True)},
        tags=["Dashboard"],
        manual_parameters=[
            openapi.Parameter(
                name = 'year',
                in_=openapi.IN_QUERY,
                description = 'Year',
                type = openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name = 'month',
                in_=openapi.IN_QUERY,
                description = 'Month (1-12)',
                type = openapi.TYPE_INTEGER,

            )
        ]
    )
    @permission_classes([IsAuthenticated])
    def get_statistics_date(self, request, pk):
        year = int(request.query_params.get('year', 2026))
        month = int(request.query_params.get('month', 1))

        if not Category.objects.filter(id=pk).first():
            return Response({'error': 'Category not found'}, status=status.HTTP_404_NOT_FOUND)

        _, day_number = calendar.monthrange(year, month)

        category = (Category.objects.filter(
            id=pk,
            products_categories__order_items__order__created_at__year=year,
            products_categories__order_items__order__created_at__month=month
        )
        .annotate(
            total_sum=Sum('products_categories__order_items__order__total_price'),
            discount_price=Sum('products_categories__order_items__discount_price'),
            day = F("products_categories__order_items__order__created_at__date__day")
        )
        .values(
            'total_sum',
            'discount_price',
            'day'
        )

        )

        data = {c["day"]: c for c in category}
        return Response({
            "id": pk,
            "content": [
                {
                    "day": f"{year}-{month:02d}-{d:02d}",
                    "discount_price": data.get(d, {}).get('discount_price', 0),
                    "total_sum": data.get(d, {}).get('total_sum', 0),
                }
                for d in range(1, day_number + 1)
            ]
        })

    @swagger_auto_schema(
        responses={200: CategoryStatisticsSerializer(many=True)},
        tags=["Dashboard"],
        manual_parameters=[
            openapi.Parameter(
                name="year",
                in_=openapi.IN_QUERY,
                description="Year",
                type = openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name  = 'month',
                in_=openapi.IN_QUERY,
                description = 'Month (1-12)',
                type = openapi.TYPE_INTEGER,
            )
        ]
    )
    @permission_classes([IsAuthenticated])
    def get_statistics_by_category(self, request):
        year = request.query_params.get('year', None)
        month = request.query_params.get('month', None)

        if not year or not  month:
            return Response({'error': 'Year or month required'}, status=status.HTTP_400_BAD_REQUEST)


        total_order = Order.objects.filter(created_at__year=year,created_at__month=month).count()
        if not total_order:
            return Response({"total_orders": 0, "category": []})

        category = Category.objects.annotate(
            orders_count=Count(
                'products_categories__order_items__order',
                filter=Q(
                    products_categories__order_items__order__created_at__year=year,
                    products_categories__order_items__order__created_at__month=month,
                ),
                distinct=True
            )
        ).annotate(
            percent=Cast(F('orders_count'), FloatField()) * 100 / total_order
        )


        serializer = CategoryStatisticsSerializer(category, many=True, context={'request': request})
        return Response({
            "total_orders": total_order,
            "category": serializer.data
        })
    
    @swagger_auto_schema(
        responses={200: CategoryCountSerializer()},
        tags=["Category"],
    )
    @permission_classes([IsAuthenticated])
    def get_category_count(self, request, pk):
        category = get_category_detailed(pk=pk)
    
        if not category:
            return Response({'error': 'Category not found'}, status=status.HTTP_404_NOT_FOUND)

        result = CategoryCountSerializer(category, context={'request': request}).data
        return Response({'result': result}, status=status.HTTP_200_OK)
    



class ProductViewSet(ViewSet):
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('page', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('size', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
            openapi.Parameter('q', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING),
            openapi.Parameter('free_shipping', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_BOOLEAN),
            openapi.Parameter('pickup_available', openapi.IN_QUERY, description="Query string",
                              type=openapi.TYPE_BOOLEAN),
            openapi.Parameter('flag', openapi.IN_QUERY, description="Query string", type=openapi.TYPE_STRING,
                              enum=["new", "sale", "free_ship"]),
            openapi.Parameter("category_id", openapi.IN_QUERY, description="Query string", type=openapi.TYPE_INTEGER),
        ],
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def list(self, request):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 10)
        query = request.query_params.get('q', None)
        free_shipping = request.query_params.get('free_shipping', None)
        pickup_available = request.query_params.get('pickup_available', None)
        flag = request.query_params.get('flag', None)
        category_id = request.query_params.get('category_id', None)

        if not str(page).isdigit() or not str(size).isdigit():
            return Response({'response': "", 'error': 'Parameter error', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)
        filters = Q()
        if query:
            products_qs = Product.objects.annotate(
                similarity=TrigramSimilarity('name', query)
            ).filter(similarity__gte=0.08)

            product_ids = list(products_qs.values_list('id', flat=True))
            filters = Q(id__in=product_ids)

        if free_shipping is not None:
            filters &= Q(free_shipping=str(free_shipping).lower() == "true")

        if pickup_available is not None:
            filters &= Q(pickup=str(pickup_available).lower() == "true")

        if flag is not None:
            filters &= Q(flag=flag)

        if category_id is not None:
            filters &= Q(category_id=category_id)

        products = get_product(
            context={"request": request},
            page=int(page),
            filters=filters,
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
        serializer = ProductFilterSerializer(data=request.data, context={'request': request})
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
        responses={200: ProductSerializer(many=True)},
        tags=['Product']
    )
    def get_popular_products_list(self, request):
        products_query = Product.objects.filter(is_active=True, product__is_verified=True).order_by(
            '-number_of_sales', '-available')[:5]
        serializer = ProductSerializer(products_query, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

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

    @swagger_auto_schema(
        tags=['Product']
    )
    def most_viewed_products_list(self, request):
        products = Product.objects.all().order_by('-view_count')[:5]
        serializer = ProductSerializer(products, many=True, context={"request": request}).data
        return Response(data=serializer, status=status.HTTP_200_OK)


class CheckPromoCodeView(ViewSet):
    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'promo_code': openapi.Schema(type=openapi.TYPE_STRING, description='Promo code'),
                'product_ids': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Items(type=openapi.TYPE_INTEGER),
                    description='List of Product IDs'
                ),
            },
            required=['promo_code', 'product_ids'],
        ),
        responses={200: openapi.Response(description='Active promo code')},
        tags=['PromoCode']
    )
    def check_promo_code(self, request):
        promo_code_str = request.data.get('promo_code')
        product_ids = request.data.get('product_ids', [])

        promocode = PromoCode.objects.filter(promocode=promo_code_str).first()
        if not promocode:
            return Response({'result': '', 'error': 'Promo code not found', 'ok': False, 'type': 'promocode_not_found'}, status=status.HTTP_404_NOT_FOUND)

        if not promocode.active:
            return Response({'result': '', 'error': 'Promo code is not active', 'ok': False, 'type': 'promocode_is_not_active'}, status=status.HTTP_400_BAD_REQUEST)

        now = datetime.now().date()
        if not promocode.start_date <= now < promocode.end_date:
            return Response({'result': '', 'error': 'Promo code is expired', 'ok': False, 'type': 'promocode_is_expired'}, status=status.HTTP_400_BAD_REQUEST)

        if PromoCodeUsage.objects.filter(user=request.user, promocode__promocode=promocode).exists():
            return Response({'result': '', 'error': 'Promo code already redeemed.', 'ok': False,'type': 'promocode_already_redeemed'}, status=status.HTTP_400_BAD_REQUEST)

        if promocode.current_quantity >= promocode.max_quantity:
            return Response({'result': '', 'error': 'Promo code limit is up', 'ok': False, 'type': 'promocode_limit_is_up'}, status=status.HTTP_400_BAD_REQUEST)

        rules = PromoCodeRule.objects.filter(promocode=promocode)
        response = []
        for product in product_ids:
            prod = Product.objects.filter(id=product).first()
            is_valid_for_product = False
            for rule in rules:
                if (rule.product and rule.product_id == prod.id) or (rule.category and rule.category_id == prod.category_id):
                    is_valid_for_product = True
                    response.append({
                        'product_id': prod.id,
                        'is_used': True
                    })

            if not is_valid_for_product:
                response.append({
                    'product_id': prod.id,
                    'is_used': False
                })

        serializer = PromoCodeSerializer(promocode, context={"request": request})
        return Response({
            'response': response,
            'promo_code': serializer.data,
            'ok': True,
            'type': 'promocode_success'
        }, status=status.HTTP_200_OK)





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
            if PromoCodeUsage.objects.filter(user=user, promocode__promocode=promocode).exists():
                return Response({'result': '', 'error': 'Promo code already redeemed.', 'ok': False},
                                status=status.HTTP_400_BAD_REQUEST)
            promo_code_and_prise = price_with_discount_promocode(promocode, serializer_data.validated_data['products'], total_price)
            if promo_code_and_prise['ok']:
                old_total = total_price

                new_total = promo_code_and_prise['response']
                order.total_price = new_total
                order.promo_code = promo_code_and_prise['data']
                order.sale_price = sale_price
                order.sale_price_promo_code = old_total - new_total

                order.save(update_fields=['total_price', 'sale_price', 'promo_code', 'sale_price_promo_code'])
                promo = PromoCode.objects.filter(promocode=promocode).first()
                if promo.current_quantity >= promo.max_quantity:
                    promo.active = False
                    return Response({'result': '', 'error': 'The usage limit for this promo code has been reached',})
                promo.current_quantity += 1
                promo.save()


                PromoCodeUsage.objects.create(user=user, promocode=promo, order=order, total=promo_code_and_prise['response'])

                return Response({'result': serializer.data, 'ok': True, }, status=status.HTTP_201_CREATED)
        order.total_price = total_price
        order.sale_price = sale_price
        order.save(update_fields=['total_price', 'sale_price'])
        delivery_address = data.get("delivery_address")
        if delivery_address:
            address = ShippingAddress.objects.filter(id=delivery_address).first()
            if address:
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
        else:
            message = (
                f"💸 <b>Новый заказ!</b>\n\n"
                f"🧾 Заказ №{order.id}\n"
                f"💰 Сумма: {order.total_price if order.total_price else '0'} сум\n"
                f"💳 Метод оплаты: {order.payment_method if order.payment_method else 'Нет данных'}\n"
                f"👤 Полное имя покупателя: {order.full_name if order.full_name else 'Гость'}\n"
                f"📱 Номер телефона покупателя: {order.phone_number if order.phone_number else 'Нет номера'}\n"
                f"🔗 <a href='{settings.DOMAIN}admin/store/order/{order.id}/change/'>Открыть в админке</a>\n"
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
            return Response({'result': OrderSerializer(order, context={"request": request}).data, 'ok': True},
                            status=status.HTTP_200_OK)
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
        operation_summary='Show Orders',
        operation_description='Show Orders',
        responses={200: OrderDetailSerializer()},
        tags=['Order']
    )
    def get_order_object(self, request, pk=None):
        order = Order.objects.filter(id=pk).first()
        if not order:
            return Response(data={'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = OrderDetailSerializer(order, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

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

    @swagger_auto_schema(
        operation_summary='Cards',
        operation_description='Sale Info Cards',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='time',
                in_=openapi.IN_QUERY,
                description='Statistics filter by time',
                type=openapi.TYPE_STRING,
            ),
        ]
    )
    @permission_classes([IsAuthenticated])
    def cards(self, request):
        time_filter = request.query_params.get("time")

        ranges = get_ranges(time_filter)

        if not ranges[0]:
            orders_qs = Order.objects.all()
            return Response({
                "usersCount": {
                    "count": User.objects.count(),
                    "percent": 0
                },
                "productsCount": {
                    "count": Product.objects.count(),
                    "percent": 0
                },
                "ordersCount": {
                    "count": orders_qs.count(),
                    "percent": 0
                },
                "totalSales": {
                    "count": orders_qs.aggregate(total=Sum("total_price"))["total"] or 0,
                    "percent": 0
                },
                "promocodeCount": {
                    "count": PromoCodeUsage.objects.count(),
                    "percent": 0
                }
            })

        current_start, current_end, prev_start, prev_end = ranges

        users_current = User.objects.filter(created_at__range=(current_start, current_end)).count()
        products_current = Product.objects.filter(created_at__range=(current_start, current_end)).count()
        orders_current_qs = Order.objects.filter(created_at__range=(current_start, current_end))
        orders_current = orders_current_qs.count()
        sales_current = orders_current_qs.aggregate(total=Sum("total_price"))["total"] or 0
        promocode_usages_current = PromoCodeUsage.objects.filter(created_at__range=(current_start, current_end)).count()

        users_prev = User.objects.filter(created_at__range=(prev_start, prev_end)).count()
        products_prev = Product.objects.filter(created_at__range=(prev_start, prev_end)).count()
        orders_prev_qs = Order.objects.filter(created_at__range=(prev_start, prev_end))
        orders_prev = orders_prev_qs.count()
        sales_prev = orders_prev_qs.aggregate(total=Sum("total_price"))["total"] or 0
        promocode_usages_prev = PromoCodeUsage.objects.filter(created_at__range=(prev_start, prev_end)).count()

        return Response({
            "usersCount": {
                "count": users_current,
                "percent": get_percent_diff(users_current, users_prev)
            },
            "productsCount": {
                "count": products_current,
                "percent": get_percent_diff(products_current, products_prev)
            },
            "ordersCount": {
                "count": orders_current,
                "percent": get_percent_diff(orders_current, orders_prev)
            },
            "totalSales": {
                "count": sales_current,
                "percent": get_percent_diff(sales_current, sales_prev)
            },
            "promocodeCount": {
                "count": promocode_usages_current,
                "percent": get_percent_diff(promocode_usages_current, promocode_usages_prev)
            }
        })

    @swagger_auto_schema(
        operation_summary='Orders',
        operation_description='Orders count by day for a given month and year',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='The year of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='The month of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
        ],
        responses={200: OrdersTotalSerializer(many=True)}
    )
    @permission_classes((IsAuthenticated))
    def dashboard_order_count(self, request):
        today = date.today()

        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))

        start_date = date(year, month, 1)
        last_day_of_month = monthrange(year, month)[1]
        end_date = date(year, month, last_day_of_month)

        orders_qs = (
            Order.objects
            .filter(created_at__date__range=(start_date, end_date))
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(total=Sum("id"))
            .order_by("day")
        )

        orders_dict = {o["day"]: o["total"] for o in orders_qs}
        result = []
        current_day = start_date

        while current_day <= end_date:
            result.append({
                "day": current_day,
                "total": orders_dict.get(current_day, 0)
            })
            current_day += timedelta(days=1)

        return Response(result, status=200)

    @swagger_auto_schema(
        operation_summary='Orders',
        operation_description='Orders count by day for a given month and year',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='The year of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='The month of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
        ],
        responses={200: OrdersTotalSerializer(many=True)}
    )
    @permission_classes([IsAuthenticated])
    def dashboard_order_total_price(self, request):
        today = date.today()

        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))

        start_date = date(year, month, 1)
        last_day_of_month = monthrange(year, month)[1]
        end_date = date(year, month, last_day_of_month)

        orders_qs = (
            Order.objects
            .filter(created_at__date__range=(start_date, end_date))
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(total=Sum("total_price"))
            .order_by("day")
        )

        orders_dict = {o["day"]: o["total"] for o in orders_qs}
        result = []
        current_day = start_date

        while current_day <= end_date:
            result.append({
                "day": current_day,
                "total": orders_dict.get(current_day, 0)
            })
            current_day += timedelta(days=1)

        return Response(result, status=200)

    @swagger_auto_schema(
        operation_summary='Orders',
        operation_description='Orders delete',
        tags=['Order'],
        responses={200: OrderSerializer()}

    )
    def delete(self, request, pk=None):
        order = Order.objects.filter(id=pk).first()
        if order:
            order.delete()
            return Response(data={"result": True, "ok": True}, status=status.HTTP_200_OK)
        return Response({'error': 'Category not found'}, status=status.HTTP_404_NOT_FOUND)

    @swagger_auto_schema(
        operation_summary='Orders',
        operation_description='Orders change',
        tags=['Order'],
        responses={200: OrderSerializer()},
        request_body=OrderSerializer()
    )
    def update(self, request, pk=None):
        order = Order.objects.filter(id=pk).first()
        if not order:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = OrderSerializer(order, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(data=serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary='Order ',
        operation_description='User Order',
        responses={200: OrderSerializer(many=True)},
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='page',
                in_=openapi.IN_QUERY,
                description='Order page',
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description='Order size',
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='order_status',
                in_=openapi.IN_QUERY,
                description='Order status',
                type=openapi.TYPE_INTEGER,
                enum=["0", "1", "2", "3", "4", "5", "6", "7", "8"],
            ),
            openapi.Parameter(
                name='start_date',
                in_=openapi.IN_QUERY,
                description='Start date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='end_date',
                in_=openapi.IN_QUERY,
                description='End date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='category_id',
                in_=openapi.IN_QUERY,
                description='Category id',
                type=openapi.TYPE_INTEGER,
            )
        ],

    )
    @permission_classes([IsAuthenticated])
    def get_user_order(self, request, pk=None):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 20)
        order_status = request.query_params.get('order_status')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        category_id = request.query_params.get('category_id')
        order_list = get_user_order_list(context={'request': request}, page=page, size=size, pk=pk,
                                         order_status=order_status,
                                         start_date=start_date, end_date=end_date, category_id=category_id)
        return Response(order_list, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary='Order ',
        operation_description='User Order',
        responses={200: OrderSerializer(many=True)},
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='order_status',
                in_=openapi.IN_QUERY,
                description='Order status',
                type=openapi.TYPE_INTEGER,
                enum=["0", "1", "2", "3", "4", "5", "6", "7", "8"],
            ),
            openapi.Parameter(
                name='start_date',
                in_=openapi.IN_QUERY,
                description='Start date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='end_date',
                in_=openapi.IN_QUERY,
                description='End date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='category_id',
                in_=openapi.IN_QUERY,
                description='Category id',
                type=openapi.TYPE_INTEGER,
            )
        ],

    )
    @permission_classes([IsAuthenticated])
    def get_user_order_statistic(self, request, pk=None):
        order_status = request.query_params.get('order_status')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        category_id = request.query_params.get('category_id')
        order_query = Order.objects.filter(user__id=pk)
        if order_status:
            order_query = order_query.filter(status=order_status)
        if category_id:
            order_query = order_query.filter(
                items__product__product__category_id=category_id
            ).distinct()
        if start_date and end_date:
            order_query = order_query.filter(
                created_at__date__range=[start_date, end_date]
            )
        elif start_date:
            order_query = order_query.filter(
                created_at__date__gte=start_date
            )
        elif end_date:
            order_query = order_query.filter(
                created_at__date__lte=end_date
            )

        total_sum = order_query.aggregate(total_sum=Sum('total_price'))['total_sum']
        active_orders = order_query.filter(status__in=[0, 3, 4, 5]).count()
        cancelled = order_query.filter(status=8).count()
        last_order = order_query.order_by('-created_at').first()

        response = {
            "total_sum": total_sum,
            "active_orders": active_orders,
            "cancelled": cancelled,
            "last_order_date": last_order.created_at if last_order else None,
            "last_order": OrderDetailSerializer(last_order).data if last_order else None,
        }

        return Response(response, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary='All Orders',
        operation_description='Get all orders with pagination and filters',
        responses={200: OrderDetailSerializer(many=True)},
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='page',
                in_=openapi.IN_QUERY,
                description='Page number',
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description='Page size',
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='user',
                in_=openapi.IN_QUERY,
                description='User ID',
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                name='start_date',
                in_=openapi.IN_QUERY,
                description='Start date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='end_date',
                in_=openapi.IN_QUERY,
                description='End date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='order_status',
                in_=openapi.IN_QUERY,
                description='Order status',
                type=openapi.TYPE_INTEGER,
                enum=[0, 1, 2, 3, 4, 5, 6, 7],
            ),
            openapi.Parameter(
                name='type',
                in_=openapi.IN_QUERY,
                description='Order type',
                type=openapi.TYPE_STRING,
                enum = ["D","T"]
            ),
            openapi.Parameter(
                name='search',
                in_=openapi.IN_QUERY,
                description='Order ID',
                type=openapi.TYPE_INTEGER,
            )
        ],
    )
    def get_all_orders(self, request):
        page = int(request.query_params.get('page', 1))
        size = int(request.query_params.get('size', 20))
        user_id = request.query_params.get('user')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        order_status = int(request.query_params.get('order_status', 0))
        type = request.query_params.get('type','D')
        search = int(request.query_params.get('search',0))



        orders = get_all_orders_service(
            request=request,
            page=page,
            size=size,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            order_status=order_status,
            type=type,
            search=search,
        )

        return Response(orders, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary='Orders',
        operation_description='Get last order of last 10 users',
        responses={200: UserLastOrderSerializer(many=True)},
        tags=['Dashboard'],
    )
    @permission_classes([IsAuthenticated])
    def get_user_last_order(self, request):
        last_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
        serializer = UserLastOrderSerializer(last_orders, many=True)
        return Response(serializer.data)


class AddProduct(ViewSet):
    @swagger_auto_schema(
        operation_summary='Add Product for telegram bot',
        operation_description='Add Product Information',
        tags=['AddProduct']
    )
    def add_product(self, request):
        import os
        from django.core.files.storage import FileSystemStorage
        from .utils import create_product_for_xlsx, create_base_product_for_xlsx

        type_ = request.data.get('type')
        if not type_ or type_ not in ('product', 'base_product'):
            Response(
                data={'response': '', 'error': 'Type not found', 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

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
            return Response(data={'result': '', 'error': 'Product not created', 'ok': False},
                            status=status.HTTP_400_BAD_REQUEST)

        return Response(data={'result': 'Mahsulotlar muvaffaqiyatli yuklandi'}, status=status.HTTP_200_OK)


class PromoCodeViewSet(ViewSet):
    @swagger_auto_schema(
        request_body=PromoCodeCreateSerializer,
        responses={200: PromoCodeDetailSerializer(many=True)},
        tags=['PromoCode'],
    )
    def post(self, request):
        promocode = PromoCode.objects.filter(promocode__iexact=request.data['promocode']).exists()
        if promocode:
            return Response({"error": "promocode already exists"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = PromoCodeCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        responses={200: PromoCodeSerializer(many=True)},
        tags=['PromoCode'],
    )
    def delete(self, request, pk):
        promocode = PromoCode.objects.get(id=pk)
        if promocode:
            promocode.delete()
            return Response({'result': True, 'ok': True}, status=status.HTTP_202_ACCEPTED)
        return Response({'result': 'promocode not found'}, status=status.HTTP_404_NOT_FOUND)

    @swagger_auto_schema(
        request_body=PromoCodeUpdateSerializer,
        responses={200: PromoCodeDetailSerializer(many=True)},
        tags=['PromoCode'],
    )
    def patch(self, request, pk):
        promocode = PromoCode.objects.get(pk=pk)
        if not promocode:
            return Response({'result': 'promocode not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = PromoCodeUpdateSerializer(promocode, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_202_ACCEPTED)

    @swagger_auto_schema(
        responses={200: PromoCodeSerializer(many=True)},
        tags=['PromoCode'],
        manual_parameters=[
            openapi.Parameter(
                name='search',
                in_=openapi.IN_QUERY,
                description='Promocode search',
                type=openapi.TYPE_STRING
            ),
            openapi.Parameter(
                name='start_date',
                in_=openapi.IN_QUERY,
                description='Start date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='end_date',
                in_=openapi.IN_QUERY,
                description='End date (YYYY-MM-DD)',
                type=openapi.TYPE_STRING,
                format='date'
            ),
            openapi.Parameter(
                name='min',
                in_=openapi.IN_QUERY,
                description='Minimum Discount',
                type=openapi.TYPE_INTEGER,

            ),
            openapi.Parameter(
                name='max',
                in_=openapi.IN_QUERY,
                description='Maximum Discount',
                type=openapi.TYPE_INTEGER,
            ),
        ]
    )
    def get(self, request):
        search = request.query_params.get('search', None)
        start_date = request.query_params.get('start_date', None)
        end_date = request.query_params.get('end_date', None)
        min = request.query_params.get('min', None)
        max = request.query_params.get('max', None)

        promocodes = PromoCode.objects.annotate(usages_count=Count('usages'))

        if start_date:
            promocodes = promocodes.filter(start_date__gte=start_date)
        if end_date:
            promocodes = promocodes.filter(end_date__lte=end_date)
        if min is not None and max is not None:
            promocodes = promocodes.filter(discount__gte=min, discount__lte=max)
        if search:
            promocodes = promocodes.annotate(
                similarity=TrigramSimilarity("promocode", search)
            ).filter(similarity__gte=0.08)

        serializer = PromoCodeDetailSerializer(promocodes, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: PromoCodeDetailSerializer(many=True)},
        tags=['PromoCode'],
    )
    def get_promo_code(self, request, pk=None):
        promocode = PromoCode.objects.filter(id=pk).first()
        if not promocode:
            return Response({'result': 'promocode not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = PromoCodeDetailSerializer(promocode, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: PromoCodeDetailSerializer(many=True)},
        tags=['PromoCode'],
        manual_parameters=[
            openapi.Parameter(
                name='page',
                in_=openapi.IN_QUERY,
                description='Promocode page',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description='Promocode size',
                type=openapi.TYPE_INTEGER,
            )
        ],
    )
    def get_promo_code_usage(self, request, pk=None):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 20)
        promocode_list = get_promo_code_usage_list(context={'request': request}, page=page, size=size, pk=pk)
        return Response(promocode_list, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: PromoCodeRuleSerializer(many=True)},
        tags=['PromoCode'],
        manual_parameters=[
            openapi.Parameter(
                name='page',
                in_=openapi.IN_QUERY,
                description='Promocode page',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description='Promocode size',
                type=openapi.TYPE_INTEGER,
            )
        ]
    )
    def get_promo_code_rules(self, request, pk=None):
        page = request.query_params.get('page', 1)
        size = request.query_params.get('size', 20)
        promocode_list = get_promo_code_rule_list(context={'request': request}, page=page, size=size, pk=pk)
        return Response(promocode_list, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        tags=['PromoCode'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='Year',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='Month (1-12)',
                type=openapi.TYPE_INTEGER,
            )
        ]
    )
    def get_promo_code_usage_statistic(self,request):
        year = int(request.query_params.get('year',2026))
        month = int(request.query_params.get('month', 1))

        if not year and not month:
            return Response({'error': 'year and month required'}, status=status.HTTP_400_BAD_REQUEST)

        _, day_number = calendar.monthrange(year, month)
        promocode = ( PromoCodeUsage.objects.filter(
            created_at__year=year,
            created_at__month=month,
        )
        .annotate(
            day=ExtractDay('created_at')
        )
        .values("day")
        .annotate(
            total_discount=Sum('total'),
            total_count=Count('id')

        )
        )
        data = {item['day']:item for item in promocode}
        return Response([
            {
                "date": f"{year}-{month:02d}-{day:02d}",
                "total_discount": data.get(day, {}).get('total_discount') or 0,
                "total_count": data.get(day, {}).get('total_count') or 0
            }
            for day in range(1, day_number + 1)
        ])


    @swagger_auto_schema(
        tags=['PromoCode'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='Year',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='Month (1-12)',
                type=openapi.TYPE_INTEGER,
            )
        ]
    )
    def get_promo_code_usage_statistic_detail(self,request,pk=None):
        year = int(request.query_params.get('year',2026))
        month = int(request.query_params.get('month', 1))

        if not year and not month:
            return Response({'error': 'year and month required'}, status=status.HTTP_400_BAD_REQUEST)

        _, day_number = calendar.monthrange(year, month)
        promocode = ( PromoCodeUsage.objects.filter(
            promocode_id= pk,
            created_at__year=year,
            created_at__month=month,
        )
        .annotate(
            day=ExtractDay('created_at')
        )
        .values("day")
        .annotate(
            total_discount=Sum('total'),
            total_count=Count('id')

        )
        )
        data = {item['day']:item for item in promocode}
        return Response([
            {
                "date": f"{year}-{month:02d}-{day:02d}",
                "total_discount": data.get(day, {}).get('total_discount') or 0,
                "total_count": data.get(day, {}).get('total_count') or 0
            }
            for day in range(1, day_number + 1)
        ])





class ProductCreateViewSet(ViewSet):
    @swagger_auto_schema(
        operation_summary='Create product',
        operation_description='Create product',
        tags=['Products'],
        request_body=ProductCreateSerializer
    )
    def create_product(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return Response(
            ProductCreateSerializer(product).data,
            status=status.HTTP_201_CREATED
        )


class ProductUpdateViewSet(ViewSet):

    @swagger_auto_schema(
        operation_summary='Update product',
        operation_description='Update product and basic product',
        tags=['Products'],
        request_body=ProductUpdateSerializer
    )
    def update_product(self, request, pk=None):
        product = get_object_or_404(Product, pk=pk)

        serializer = ProductUpdateSerializer(
            product,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)


class ProductDeleteViewSet(ViewSet):

    @swagger_auto_schema(
        operation_summary='Delete product',
        operation_description='Delete product',
        tags=['Products'],
    )
    def delete_product(self, request, pk=None):
        product = get_object_or_404(Product, pk=pk)

        product.delete()

        return Response("Product was deleted", status=status.HTTP_204_NO_CONTENT)


class BasicProductCreateViewSet(ViewSet):
    @swagger_auto_schema(
        operation_summary='Create product',
        operation_description='Create product',
        tags=['Products'],
        request_body=BasicProductCreateSerializer
    )
    def create_basic_product(self, request):
        serializer = BasicProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )


class BasicProductUpdateViewSet(ViewSet):

    @swagger_auto_schema(
        operation_summary='Update product',
        operation_description='Update product',
        tags=['Products'],
        request_body=BasicProductCreateSerializer
    )
    def update_basic_product(self, request, pk=None):
        product = get_object_or_404(BasicProduct, pk=pk)

        serializer = BasicProductCreateSerializer(
            product,
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)


class BasicProductDeleteViewSet(ViewSet):

    @swagger_auto_schema(
        operation_summary='Delete product',
        operation_description='Delete product',
        tags=['Products'],
    )
    def delete_basic_product(self, request, pk=None):
        product = get_object_or_404(BasicProduct, pk=pk)

        product.delete()

        return Response("Product was deleted", status=status.HTTP_204_NO_CONTENT)


class DashboardViewSet(ViewSet):
    @swagger_auto_schema(
        operation_summary='Dashboard',
        operation_description='Dashboard',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                'category',
                in_=openapi.IN_QUERY,
                description='Category of the product',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='The year of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='The month of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
        ]
    )
    @permission_classes((IsAuthenticated))
    def dashboard_category_sales(self, request):
        today = date.today()

        category_id = request.query_params.get('category', None)
        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))

        start_date = date(year, month, 1)
        last_day_of_month = monthrange(year, month)[1]
        end_date = date(year, month, last_day_of_month)

        if category_id:
            orders = Order.objects.filter(items__product__category_id=category_id,created_at__date__range=(start_date, end_date)).distinct()
            items = OrderItem.objects.filter(order__in=orders, product__category_id=category_id)
        else:
            orders = Order.objects.filter(created_at__date__range=(start_date, end_date))
            items = OrderItem.objects.filter(order__in=orders)

        total_sales = items.aggregate(total=Sum(F('discount_price') * F('quantity')))['total'] or 0
        original_price_sum = items.filter(order__in=orders).aggregate(total=Sum(F('price') * F('quantity')))['total'] or 0
        discount_sales = original_price_sum - total_sales
        entry_price = items.filter(order__in=orders).aggregate(total=Sum(F('product__entry_price') * F('quantity')))['total'] or 0
        net_profit = total_sales - entry_price

        return Response({
            "category_id": category_id,
            "total_sales": total_sales,
            "discount_sales": discount_sales,
            "net_profit": net_profit,
            "orders_count": orders.count(),
        })


class DashboardCategoryDetailViewSet(ViewSet):
    @swagger_auto_schema(
        operation_summary='Detail view',
        operation_description='Detail view',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='The year of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='The month of the order',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='size',
                in_=openapi.IN_QUERY,
                description="Query string",
                type=openapi.TYPE_INTEGER
            ),
        ]
    )
    @permission_classes((IsAuthenticated))
    def dashboard_category_detail(self, request):
        today = date.today()
        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))
        size = request.query_params.get('size', None)
        size = int(size) if size and size.isdigit() and int(size) > 0 else None


        start_date = date(year, month, 1)
        last_day_of_month = monthrange(year, month)[1]
        end_date = date(year, month, last_day_of_month)

        order_filter = Q(
            products_categories__order_items__order__created_at__range=(start_date, end_date),
        )

        categories = Category.objects.annotate(
            count_product_val=Count('products_categories', distinct=True),
            total_sum_val=Sum(
                F('products_categories__order_items__price') * F('products_categories__order_items__quantity'),
                filter=order_filter
            ),
            discount_sum_val=Sum(
                (F('products_categories__order_items__price') - F(
                    'products_categories__order_items__discount_price')) * F(
                    'products_categories__order_items__quantity'),
                filter=order_filter
            ),
            profit_val=Sum(
                (F('products_categories__order_items__discount_price') - F('products_categories__entry_price')) * F(
                    'products_categories__order_items__quantity'),
                filter=order_filter
            ),
            orders_count_val=Count(
                'products_categories__order_items__order',
                filter=order_filter,
                distinct=True
            )
        ).order_by('-total_sum_val')[:size]

        results = []
        for category in categories:
            category.count_product = category.count_product_val

            results.append({
                "category": category,
                "total_sum": category.total_sum_val or 0,
                "discount_sum": category.discount_sum_val or 0,
                "profit": category.profit_val or 0,
                "orders_count": category.orders_count_val or 0
            })
        serializer = DashboardResultSerializer(results, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    