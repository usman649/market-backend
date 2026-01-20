from ..models import Order
from django.core.paginator import Paginator
from django.db.models import Count
from ..serializers import OrderDetailSerializer
from rest_framework.response import Response



def get_user_order_list(context:dict,page=1,size=20,pk=None):
    order_query = Order.objects.filter(user__id=pk)
    if not order_query.exists():
        return {
            'ok': False,
            'error': 'Order not found',
        }

    total_count = order_query.aggregate(total_count=Count('id'))['total_count']
    paginator = Paginator(order_query,size)
    orders = paginator.get_page(page)

    response = {
        'totalElements':total_count,
        'totalPages':paginator.num_pages,
        'size':size,
        'number':page,
        'numberOfElements':len(orders),
        'first':not orders.has_previous(),
        'last':not orders.has_next(),
        'empty':total_count == 0,
        'context':OrderDetailSerializer(orders,context=context,many=True).data


    }
    return response