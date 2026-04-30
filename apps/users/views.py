import os

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import UserSerializer, AvatarSerializer


class ProfileView(APIView):
    """
    GET  /me  — retrieve the authenticated user's profile.
    PUT  /me  — update the authenticated user's profile.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    @extend_schema(request=UserSerializer, responses={200: UserSerializer})
    def put(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class AvatarUploadView(APIView):
    """
    POST /me/avatar — upload or replace the user's avatar.
    """

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    @extend_schema(request=AvatarSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = AvatarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user: User = request.user

        # Delete old avatar file from disk
        if user.avatar:
            old_path = user.avatar.path
            if os.path.isfile(old_path):
                os.remove(old_path)

        user.avatar = serializer.validated_data["avatar"]
        user.save(update_fields=["avatar"])

        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
