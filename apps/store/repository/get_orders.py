from ..models import Order
from django.core.paginator import Paginator
from django.db.models import Count
from ..serializers import OrderDetailSerializer


def get_orders_list(context: dict, page=1, size=20, q=None):
    request = context.get('request')
    orders_query = Order.objects.filter(user=request.user).order_by('-created_at', 'status', '-updated_at')
    if q:
        orders_query = orders_query.filter(id=q)
    total_count = orders_query.aggregate(total_count=Count('id'))['total_count']

    paginator = Paginator(orders_query, size)
    orders = paginator.get_page(page)

    response = {
        "totalElements": total_count,
        "totalPages": paginator.num_pages,
        "size": size,
        "number": page,
        "numberOfElements": len(orders),
        "first": not orders.has_previous(),
        "last": not orders.has_next(),
        "empty": total_count == 0,
        "content": OrderDetailSerializer(orders, many=True, context=context).data,
    }
    return response
