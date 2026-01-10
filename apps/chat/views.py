from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from .models import Room, Support, SupportFile
from .serializers import RoomSerializer, MessageSerializer, SupportSerializer, SupportFileSerializer


class RoomViewSet(ViewSet):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={201: RoomSerializer()},
        tags=['Chat']
    )
    def create_room(self, request):
        data = request.data.copy()
        room = Room.objects.filter(user=request.user).first()
        if room is None:
            data['user'] = request.user.id
            serializer = RoomSerializer(data=data, context={"request": request})
            if serializer.is_valid():
                serializer.save()
                return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_201_CREATED)
            else:
                return Response({'result': '', 'error': serializer.errors, 'ok': False},
                                status=status.HTTP_400_BAD_REQUEST)
        elif not room.status:
            room.status = True
            room.save(update_fields=['status'])
            return Response({'result': RoomSerializer(room, context={"request": request}).data, 'ok': True}, status=status.HTTP_200_OK)
        else:
            return Response({'result': RoomSerializer(room, context={"request": request}).data, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=MessageSerializer(),
        responses={201: MessageSerializer()},
        tags=['Chat']
    )
    def crate_message(self, request):
        room = Room.objects.filter(user_id=request.user.id).first()
        data = request.data.copy()
        if room is None:
            return Response({'result': '', 'error': 'Room not found'}, status=status.HTTP_400_BAD_REQUEST)
        data['user'] = request.user.id
        data['room'] = room.id
        data['is_answered'] = False
        serializer = MessageSerializer(data=data, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_201_CREATED)
        else:
            return Response({'result': '', 'error': serializer.errors, 'ok': False}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        responses={200: RoomSerializer()},
        tags=['Chat']
    )
    def get_room(self, request):
        room = Room.objects.filter(user_id=request.user).first()
        if room is None:
            return Response({'result': '', 'error': 'Room Not Found', 'ok': True}, status=status.HTTP_401_UNAUTHORIZED)

        else:
            return Response({'result': RoomSerializer(room, context={"request": request}).data, 'ok': True}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        responses={200: 'Add Message'},
        tags=['Chat']
    )
    def get_get_room(self, request):
        return Response({'message': 'This is the GET request for adding a message'}, status=status.HTTP_200_OK)


class SupportViewSet(ViewSet):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        request_body=SupportSerializer(),
        responses={201: SupportSerializer()},
        tags=['Chat']
    )
    def create(self, request):
        data = request.data.copy()
        files = request.FILES.getlist('files')
        data['user'] = request.user.id
        serializer = SupportSerializer(data=data, context={"request": request})
        if serializer.is_valid():
            support_instance = serializer.save()
            if files:
                for file in files:
                    support_file = SupportFile.objects.create(support=support_instance, file=file)
                    support_file.save()
            return Response({'result': serializer.data, 'ok': True}, status=status.HTTP_201_CREATED)
        else:
            return Response({'result': '', 'error': serializer.errors,
                             'ok': False}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        responses={200: SupportSerializer()},
        tags=['Chat']
    )
    def list(self, request):
        support = Support.objects.filter(user_id=request.user.id).order_by('-created_at', 'type')
        return Response({'result': SupportSerializer(support, many=True, context={"request": request}).data,
                         'ok': True}, status=status.HTTP_200_OK)
