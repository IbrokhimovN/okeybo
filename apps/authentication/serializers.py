from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail

from apps.users.models import User
from common.phone import normalize_phone


class SendOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)

    def validate_phone(self, value):
        return normalize_phone(value)


class VerifyOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_phone(self, value):
        return normalize_phone(value)


class SetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(min_length=8, write_only=True)
    password_confirm = serializers.CharField(min_length=8, write_only=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                ErrorDetail("PASSWORDS_DO_NOT_MATCH", code="PASSWORDS_DO_NOT_MATCH")
            )
        return attrs


class SignInSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField()

    def validate_phone(self, value):
        return normalize_phone(value)

    def validate(self, attrs):
        phone = attrs["phone"]
        password = attrs["password"]

        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                ErrorDetail("INVALID_CREDENTIALS", code="INVALID_CREDENTIALS")
            )

        if not user.check_password(password):
            raise serializers.ValidationError(
                ErrorDetail("INVALID_CREDENTIALS", code="INVALID_CREDENTIALS")
            )

        attrs["user"] = user
        return attrs
