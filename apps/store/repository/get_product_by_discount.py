from ..models import Product
from django.core.paginator import Paginator
from django.db.models import Count
from ..serializers import ProductSerializer


def get_product_by_discount(context: dict, page=1, page_size=10):
    products_query = Product.objects.filter(discount__gt=0, available__gte=0, is_active=True).order_by('-discount',
                                                                                                       '-available')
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
        "content": ProductSerializer(products, many=True, context=context).data,
    }
    return response
