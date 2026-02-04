from django.http import JsonResponse
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin
from utils import chek_token


class AuthenticationMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):

        target_urls = [
            reverse('auth_me'), reverse('delete_account'), reverse('update'), reverse('create_room'),
            reverse('crate_message'), reverse('support'), reverse('create_comment'), reverse('featured-add'),
            reverse('featured-list'), reverse('order-create'),
            reverse('order-list'), reverse('order-last'),
            reverse('create_shipping'), reverse('list_shipping'),
            reverse('card-info'), reverse('total order price'),
            reverse('total orders'), reverse('user-last-order-list'),
            reverse('user-last-order-list'), reverse('came_from_users'),
            reverse('active_users'), reverse('dashboard-category-sales'),
            reverse('user'),reverse('dashboard-category-detail'),
            reverse('statistics-by-category'),
        ]
        # Target URLs where authentication is needed
        if request.path in target_urls:
            # Check token validity
            payload = chek_token.validate_token(request.headers.get('Authorization'))
            if payload is None:
                return JsonResponse({'result': "", "error": "Unauthorized access", 'ok': False}, status=401)

        return None


class AuthenticationPKMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):

        some_student_id = view_kwargs.get('pk')
        if some_student_id is None:
            return None

        target_urls = [
            reverse('order-canceled', kwargs={'pk': some_student_id}),
            reverse('get-order-item', kwargs={'pk': some_student_id}),
            reverse('update_shipping', kwargs={'pk': some_student_id}),
            reverse('delete_shipping', kwargs={'pk': some_student_id}),
            reverse('user-order', kwargs={'pk': some_student_id}),
            reverse('user-order-statistic', kwargs={'pk': some_student_id}),
            reverse('user_detail', kwargs={'pk': some_student_id}),
            reverse('get_category_count', kwargs={'pk': some_student_id}),
            reverse('category-statistics-date', kwargs={'pk': some_student_id}),
        ]
        # Target URLs where authentication is needed
        if request.path in target_urls:
            # Check token validity
            payload = chek_token.validate_token(request.headers.get('Authorization'))
            if payload is None:
                return JsonResponse({'result': "", "error": "Unauthorized access", 'ok': False}, status=401)

        return None
