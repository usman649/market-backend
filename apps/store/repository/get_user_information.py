from ..models import User
from django.core.paginator import Paginator
from apps.authentication.serializers import UserGetSerializer
from django.db.models import Count


def get_user_list(context: dict, page=1, size=20, q=None):
    users_query = User.objects.all()
    if q:
        users_query = users_query.filter(id=q)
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
