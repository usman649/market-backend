from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from .models import ShippingAddress
from .serializers import ShippingSerializer, ShippingCreateSerializer


class ShippingAddressViewSet(ViewSet):

    @swagger_auto_schema(
        operation_description="Shipping Address create",
        request_body=ShippingSerializer,
        responses={201: openapi.Response(description="Shipping Address created")},
        tags=['Shipping']
    )
    def create(self, request):
        data = request.data

        data['user'] = request.user.id
        serializer = ShippingCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(data={'result': serializer.data, 'ok': True}, status=status.HTTP_201_CREATED)
        return Response(data={'result': '', 'error': serializer.errors, 'ok': False},
                        status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_description="Shipping Address list",
        responses={200: openapi.Response(description="Shipping Address list")},
        tags=['Shipping']
    )
    def list(self, request):
        shipping_list = ShippingAddress.objects.filter(user_id=request.user.id).order_by('-main_address')
        serializer = ShippingSerializer(shipping_list, many=True)
        return Response(
            data={'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK
        )

    @swagger_auto_schema(
        operation_description="Shipping Address deleted",
        responses={200: openapi.Response(description="Shipping Address deleted")},
        tags=['Shipping']
    )
    def delete(self, request, pk):
        deleted_shipping_address = ShippingAddress.objects.filter(user_id=request.user.id)
        if deleted_shipping_address.filter(id=pk, main_address=True) and deleted_shipping_address.count() != 1:
            main = deleted_shipping_address.exclude(id=pk).first()
            main.main_address = True
            main.save(update_fields=['main_address'])
            deleted_shipping_address.filter(id=pk, main_address=True).delete()
            return Response(
                data={'result': 'Shipping Address deleted', 'ok': True}, status=status.HTTP_202_ACCEPTED
            )
        if deleted_shipping_address.filter(id=pk) and deleted_shipping_address.count() != 1:
            deleted_shipping_address.filter(id=pk).first().deleted()
            return Response(
                data={'result': 'Shipping Address deleted', 'ok': True}, status=status.HTTP_202_ACCEPTED
            )
        return Response({'result': '', 'error': 'To delete a primary address, you must enter a new address !'},
                        status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_description="Shipping Address Update",
        request_body=ShippingSerializer,
        responses={200: ShippingSerializer()},
        tags=['Shipping']
    )
    def updateview(self, request, pk):
        shipping_address = ShippingAddress.objects.filter(id=pk).first()
        if shipping_address:
            serializer = ShippingCreateSerializer(shipping_address, data=request.data, partial=True,
                                                  context={'request': request})
            if serializer.is_valid():
                serializer.save()
                return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_200_OK)
            return Response({'error': serializer.errors, 'ok': False}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'error': 'Shipping Address not found', 'ok': False}, status=status.HTTP_404_NOT_FOUND)
