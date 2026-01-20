from ..models import User
from django.core.paginator import Paginator
from apps.authentication.serializers import UserGetSerializer
from django.db.models import Count,Q
from django.contrib.postgres.search import TrigramSimilarity

def get_user_list(context: dict, page=1, size=20,gender=None,search=None):
    users_query = User.objects.all()
    if gender:
        users_query = users_query.filter(gender=gender)

    if search:
        users_qs = users_query.annotate(
            similarity=(
                    TrigramSimilarity('full_name', search) +
                    TrigramSimilarity('phone_number', search)
            )
        ).filter(similarity__gte=0.08).order_by('-similarity')

        user_ids = list(users_qs.values_list('id', flat=True))
        users_query = users_query.filter(id__in=user_ids)




    total_count = users_query.aggregate(total_count=Count('id'))['total_count']

    paginator = Paginator(users_query, size)
    users = paginator.get_page(page)
    response = {
        'totalElements': total_count,
        'totalPages': paginator.num_pages,
        'size': size,
        'number': page,
        'numberOfElements': len(users),
        'first': not users.has_previous(),
        'last': not users.has_next(),
        'empty': total_count == 0,
        'content': UserGetSerializer(users, many=True, context=context).data,
    }
    return response
