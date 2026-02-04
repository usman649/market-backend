from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.decorators import permission_classes
from rest_framework.permissions import  IsAuthenticated
from .models import FAQ, AboutUs, Banner, Partner, DeleteButton
from .serializers import FAQSerializer, AboutUsSerializer, BannerSerializer, PartnerSerializer, DeleteButtonSerializer
from ..store.models import Product, Order
from apps.base.models import Visitor

from rest_framework.decorators import api_view
from datetime import date
import calendar
from django.db.models import Count
from django.db.models.functions import TruncDate


class BaseViewSet(ViewSet):

    @swagger_auto_schema(
        operation_description="Frequently Asked Question list",
        responses={200: "A list of frequently asked questions has been sent"},
        tags=['Base']
    )
    def faq_list(self, request):
        faqs = FAQ.objects.filter(is_active=True).all()
        serializer = FAQSerializer(faqs, many=True, context={'request': request})
        return Response(
            data={'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK
        )

    @swagger_auto_schema(
        operation_description="Basic information about our Store",
        responses={200: "Basic information about our Store has been sent"},
        tags=['Base']
    )
    def about_us(self, request):
        about_us = AboutUs.objects.all().first()
        serializer = AboutUsSerializer(about_us, context={'request': request})
        return Response(
            data={'result': serializer.data, 'ok': True, }, status=status.HTTP_200_OK
        )

    @swagger_auto_schema(
        responses={200: BannerSerializer()},
        manual_parameters=[
            openapi.Parameter('type', openapi.IN_QUERY, description="Banner type", type=openapi.TYPE_STRING),
        ],
        tags=['Base'])
    def list_banners(self, request):
        queryset = request.query_params.get('type')
        if queryset is not None and queryset == 'web':
            banners = Banner.objects.filter(is_published=True, is_web=True)
        else:
            banners = Banner.objects.filter(is_published=True, is_web=False)
        return Response(
            {'result': BannerSerializer(banners, many=True, context={'request': request}).data, 'ok': True}

        )

    @swagger_auto_schema(responses={200: PartnerSerializer()}, tags=['Base'])
    def list_partner(self, request):
        partners = Partner.objects.filter(is_published=True)

        return Response(
            {'result': PartnerSerializer(partners, many=True, context={'request': request}).data, 'ok': True}
        )

    @swagger_auto_schema(
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'result': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'product_count': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'stores_count': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'orders_count': openapi.Schema(type=openapi.TYPE_INTEGER),
                    }
                )
            }
        )},
        tags=['Base']
    )
    def get_statistics(self, request):
        product_count = Product.objects.count()
        orders_count = Order.objects.count()
        return Response({
            'result': {
                'product_count': product_count,
                'orders_count': orders_count
            }
            , 'ok': True}, status=status.HTTP_200_OK)


@api_view(['GET'])
def delete_button(request):
    button = DeleteButton.objects.last()
    return Response({'result': DeleteButtonSerializer(button).data, 'ok': True}, status=status.HTTP_200_OK)


class VisitorViewSet(ViewSet):

    @swagger_auto_schema(
        operation_description='Dashboard of active users by date',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='Visitor filter by year',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='Visitor filter by month',
                type=openapi.TYPE_INTEGER,
            ),
        ]
    )
    @permission_classes([IsAuthenticated])
    def get_active_users(self, request):
        year = request.query_params.get('year')
        month = request.query_params.get('month')

        if not year or not month:
            return Response({"response": "Year and month are required"}, status=status.HTTP_400_BAD_REQUEST)
        
        year = int(year)
        month = int(month)

        last_day = calendar.monthrange(year, month)[1]
        start_date = date(year, month, 1)
        end_date = date(year, month, last_day)

        visitors_by_day = (
            Visitor.objects
            .filter(created_at__date__range=(start_date, end_date))
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(count=Count('id'))
        )

        visitors_map = {
            item['day']: item['count']
            for item in visitors_by_day
        }

        response = []
        for day in range(1, last_day + 1):
            current_date = date(year, month, day)
            response.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "count": visitors_map.get(current_date, 0)
            })

        return Response(response, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_description='Dashboard of came_from users by date',
        tags=['Dashboard'],
        manual_parameters=[
            openapi.Parameter(
                name='year',
                in_=openapi.IN_QUERY,
                description='Visitor filter by year',
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                name='month',
                in_=openapi.IN_QUERY,
                description='Visitor filter by month',
                type=openapi.TYPE_INTEGER,
            ),
        ]
    )
    @permission_classes([IsAuthenticated])
    def get_users_came_from(self, request):
        year = request.query_params.get('year')
        month = request.query_params.get('month')

        if not year or not month:
            return Response({"response": "Year and month are required"}, status=status.HTTP_400_BAD_REQUEST)
        
        year = int(year)
        month = int(month)

        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        data = (
            Visitor.objects
            .filter(
                created_at__date__range=(start_date, end_date),
            )
            .values("came_from")
            .annotate(count=Count("id"))
        )

        response = [
            {"name": item["came_from"], "count": item["count"]}
            for item in data
        ]

        return Response(response, status=status.HTTP_200_OK)
    
