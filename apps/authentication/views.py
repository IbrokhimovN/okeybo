from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User
from services.otp import generate_otp, verify_otp
from services.sms import get_sms_service

from .serializers import SendOTPSerializer, VerifyOTPSerializer, SetPasswordSerializer, SignInSerializer



class SendOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    @extend_schema(request=SendOTPSerializer, responses={200: None})
    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = serializer.validated_data["phone"]

        code = generate_otp(phone)

        sms = get_sms_service()
        sms.send(phone, f"Your verification code is {code}")

        return Response({"message": "OTP sent"}, status=status.HTTP_200_OK)


class VerifyOTPView(APIView):
    """Verify the OTP and return JWT tokens."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "otp"

    @extend_schema(request=VerifyOTPSerializer, responses={200: None})
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = serializer.validated_data["phone"]
        code = serializer.validated_data["code"]

        verify_otp(phone, code)

        # Get or create user
        user, created = User.objects.get_or_create(phone=phone)
        if not user.is_verified:
            user.is_verified = True
            user.save(update_fields=["is_verified"])

        # Issue JWT
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "is_new_user": created,
            },
            status=status.HTTP_200_OK,
        )


class SetPasswordView(APIView):
    @extend_schema(request=SetPasswordSerializer, responses={200: None})
    def post(self, request):
        serializer = SetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        request.user.set_password(serializer.validated_data["password"])
        request.user.save(update_fields=["password"])

        return Response({"message": "Password set"}, status=status.HTTP_200_OK)


class SignInView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=SignInSerializer, responses={200: None})
    def post(self, request):
        serializer = SignInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )
