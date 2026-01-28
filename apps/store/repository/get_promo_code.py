from ..models import PromoCodeUsage,PromoCodeRule
from django.core.paginator import Paginator
from ..serializers import PromoCodeUsageSerializer,PromoCodeRuleSerializer
from django.db.models import Count


def get_promo_code_usage_list(context:dict,page=1,size=20,pk=None):
    promocode_query = PromoCodeUsage.objects.filter(promocode__id=pk).order_by('-created_at')
    if not  promocode_query:
        return  []

    total_count = promocode_query.aggregate(total_count=Count("id"))["total_count"]
    paginator = Paginator(promocode_query,size)
    promocode = paginator.get_page(page)

    response = {
        'totalElements': total_count,
        'totalPages': paginator.num_pages,
        'size': size,
        'number':page,
        'numberOfElements': len(promocode),
        'first':not promocode.has_previous(),
        'last':not promocode.has_next(),
        'empty':total_count == 0,
        'content':PromoCodeUsageSerializer(promocode,many=True,context=context).data

    }

    return response


def get_promo_code_rule_list(context:dict,page=1,size=20,pk=None):
    promocode_query = PromoCodeRule.objects.filter(promocode__id=pk).order_by('-created_at')
    if not promocode_query:
        return []
    total_count = promocode_query.aggregate(total_count=Count("id"))["total_count"]
    paginator = Paginator(promocode_query,size)
    promocode = paginator.get_page(page)

    response = {
        'totalElements': total_count,
        'totalPages': paginator.num_pages,
        'size': size,
        'number':page,
        'numberOfElements': len(promocode),
        'first':not promocode.has_previous(),
        'last':not promocode.has_next(),
        'empty':total_count == 0,
        "content":PromoCodeRuleSerializer(promocode,many=True,context=context).data
    }
    return response