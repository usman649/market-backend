from django.db.models import Q

from ..models import Product


def get_comparison_products(name, pk):
    combined_query = Q()
    for part in name.split():
        combined_query |= Q(name__icontains=part)
    products = Product.objects.filter(combined_query).exclude(id=pk).order_by('discount_price', '-available')[:6]

    if not products:
        product_category_id = Product.objects.get(id=pk).category_id
        products = Product.objects.filter(category_id=product_category_id).order_by('discount_price',
                                                                                    'number_of_sales',
                                                                                    'rating', '-available')[:6]
    return products
