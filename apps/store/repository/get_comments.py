from django.core.paginator import Paginator
from django.db.models import Count, Q

from ..models import ProductComment
from ..serializers import CommentSerializer


def get_comments(context, product_id, page, size, rating, image):
    comments_all = ProductComment.objects.filter(product_id=product_id).order_by('-created_at')

    filters = Q()
    if rating is not None:
        filters &= Q(rating=rating)
    if image is not None:
        filters &= Q(comment_images__isnull=False)

    comments = comments_all.filter(filters)

    paginator = Paginator(comments, size)
    products = paginator.get_page(page)

    total_elements = comments_all.aggregate(total_count=Count('id'))['total_count']

    response = {
        "totalElements": total_elements,
        "totalPages": paginator.num_pages,
        "size": size,
        "number": page,
        "numberOfElements": len(products),
        "first": not products.has_previous(),
        "last": not products.has_next(),
        "empty": total_elements == 0,
        "content": CommentSerializer(products, many=True, context=context).data,
        "rating_count": {
            '1': comments_all.filter(rating__exact=1.0).count(),
            '2': comments_all.filter(rating__exact=2.0).count(),
            '3': comments_all.filter(rating__exact=3.0).count(),
            '4': comments_all.filter(rating__exact=4.0).count(),
            '5': comments_all.filter(rating__exact=5.0).count() + 1
        }
    }
    return response
