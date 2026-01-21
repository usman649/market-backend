from django.db.models import Count

from ..models import Product, Order
from django.db.models import Q


def get_filter_by_order(pk):
    product = Product.objects.get(pk=pk)

    related_products = (
        Product.objects
        .filter(
            Q(
                order_items__order__in=Order.objects.filter(
                    items__product_id=pk
                )
            ) |
            Q(category=product.category)
        )
        .exclude(pk=pk)
        .annotate(order_count=Count('order_items'))
        .order_by('-order_count')[:5]
    )

    return related_products
