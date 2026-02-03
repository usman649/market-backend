from ..models import Category
from ..serializers import CategorySerializer, CategoryCountSerializer
from django.core.paginator import Paginator
from django.db.models import Count
from django.contrib.postgres.search import TrigramSimilarity



def get_category_list(context:dict,page=1,size=20,search=None):
    category_query = Category.objects.all()

    if search:
        category_query = category_query.annotate(
            similarity=TrigramSimilarity('name', search)
        ).filter(similarity__gte=0.08)


    total_count = category_query.aggregate(total_count=Count('id'))['total_count']
    paginator = Paginator(category_query,size)
    category = paginator.get_page(page)

    response = {
        'totalElements': total_count,
        'totalPages': paginator.num_pages,
        'size': size,
        'number': page,
        'numberOfElements': len(category),
        'first': not category.has_previous(),
        'last': not category.has_next(),
        'empty': total_count == 0,
        'content': CategorySerializer(category, many=True, context=context).data

    }

    return response


def get_category_detailed(context, pk):
    category = (
        Category.objects
        .filter(id=pk)
        .annotate(
            count_products=Count(
                "products_categories__id",
            )
        )
        .first()
    )
    return CategoryCountSerializer(category, context=context).data