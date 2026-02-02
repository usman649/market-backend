import datetime
from datetime import timedelta
from django.utils import timezone
from .models import Visitor


class SaveVisitorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if 'HTTP_X_FORWARDED_FOR' in request.META:
            ip_address = request.META['HTTP_X_FORWARDED_FOR'].split(',')[0].strip()
        else:
            ip_address = request.META.get('REMOTE_ADDR', '')

        came_from = request.COOKIES.get("came_from")
        if came_from:
            came_from = came_from.lower()
        else:
            came_from = "website"

        user_agent = request.META.get('HTTP_USER_AGENT', '')

        # IP manzili ma'lumotlar bazasida mavjud emas yoki 24 soatdan keyin kiritilgan ma'lumotlar tekshiriladi
        recent_visit = Visitor.objects.filter(ip_address=ip_address, created_at__gte=datetime.datetime.now() - timedelta(days=1),
                                              device=user_agent).exists()
        if not recent_visit:
            Visitor.objects.create(ip_address=ip_address, device=user_agent, came_from=came_from)

        response = self.get_response(request)
        return response
