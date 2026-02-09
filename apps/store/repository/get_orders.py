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


def get_all_orders_service(
    request,
    page=1,
    size=20,
    user_id=None,
    start_date=None,
    end_date=None,
    order_status=None,
    type=None,
    search=None,

):
    orders_query = Order.objects.all()
    queryset = orders_query.select_related(
        'user'
    ).order_by('-created_at')

    if user_id:
        queryset = queryset.filter(user_id=user_id)

    if start_date and end_date:
        queryset = queryset.filter(
            created_at__date__range=[start_date, end_date]
        )

    if order_status:
        queryset = queryset.filter(status=order_status)
    if type:
        queryset = queryset.filter(type=type)
    if search:
        queryset = queryset.filter(id__icontains=search)

    elif start_date:
        queryset = queryset.filter(created_at__date__gte=start_date)
    elif end_date:
        queryset = queryset.filter(created_at__date__lte=end_date)

    paginator = Paginator(queryset, size)
    page_obj = paginator.get_page(page)
    orders = paginator.get_page(page)
    serializer = OrderDetailSerializer(
        page_obj.object_list,
        many=True,
        context={'request': request}
    )

    return {
        "totalElements": paginator.count,
        "totalPages": paginator.num_pages,
        "size": size,
        "number": page,
        "numberOfElements": len(orders),
        "first": not orders.has_previous(),
        "last": not orders.has_next(),
        "empty": paginator.count == 0,
        "content": serializer.data,
    }