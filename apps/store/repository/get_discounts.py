from ..models import Order
from django.core.paginator import Paginator
from django.db.models import Count
from ..serializers import OrderInfoSerializer


def get_discounts(context: dict, page=1, page_size=10):
    request = context.get('request')
    products_query = Order.objects.filter(user_id=request.user.id, status__range=[1, 7]).order_by('-created_at')
    total_count = products_query.aggregate(total_count=Count('id'))['total_count']

    paginator = Paginator(products_query, page_size)
    products = paginator.get_page(page)

    response = {
        "totalElements": total_count,
        "totalPages": paginator.num_pages,
        "size": page_size,
        "number": page,
        "numberOfElements": len(products),
        "first": not products.has_previous(),
        "last": not products.has_next(),
        "empty": total_count == 0,
        "content": OrderInfoSerializer(products, many=True, context=context).data,
    }
    return response