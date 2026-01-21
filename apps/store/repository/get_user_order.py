from ..models import Order
from django.core.paginator import Paginator
from django.db.models import Count
from ..serializers import OrderDetailSerializer
from rest_framework.response import Response



def get_user_order_list(context:dict,page=1,size=20,pk=None,order_status=None,start_date=None,end_date=None,
                        category_id=None):
    order_query = Order.objects.filter(user__id=pk).order_by('-created_at')
    if not order_query.exists():
        return []

    if order_status:
        order_query=order_query.filter(status=order_status)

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
        'content':OrderDetailSerializer(orders,context=context,many=True).data


    }
    return response