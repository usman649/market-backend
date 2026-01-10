from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from .models import FAQ, AboutUs, Banner, Partner, DeleteButton
from .serializers import FAQSerializer, AboutUsSerializer, BannerSerializer, PartnerSerializer, DeleteButtonSerializer
from ..store.models import Product, Order

from rest_framework.decorators import api_view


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
        stores_count = Store.objects.count()
        orders_count = Order.objects.count()
        return Response({
            'result': {
                'product_count': product_count,
                'stores_count': stores_count,
                'orders_count': orders_count
            }
            , 'ok': True}, status=status.HTTP_200_OK)


@api_view(['GET'])
def delete_button(request):
    button = DeleteButton.objects.last()
    return Response({'result': DeleteButtonSerializer(button).data, 'ok': True}, status=status.HTTP_200_OK)
