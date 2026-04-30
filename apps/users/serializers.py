from PIL import Image
from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail

from .models import User

_MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2 MB
_ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}


class UserSerializer(serializers.ModelSerializer):
    has_password = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["phone", "first_name", "last_name", "avatar", "gender", "has_password", "is_verified", "created_at"]
        read_only_fields = ["phone", "is_verified", "created_at"]

    def get_has_password(self, obj) -> bool:
        return obj.has_usable_password()


class AvatarSerializer(serializers.Serializer):
    avatar = serializers.ImageField()

    def validate_avatar(self, image):
        if image.size > _MAX_AVATAR_SIZE:
            raise serializers.ValidationError(
                ErrorDetail("FILE_TOO_LARGE", code="FILE_TOO_LARGE")
            )

        try:
            img = Image.open(image)
            fmt = img.format  # PIL normalizes: JPEG, PNG, WEBP
            if fmt not in _ALLOWED_PIL_FORMATS:
                raise serializers.ValidationError(
                    ErrorDetail("INVALID_FILE_TYPE", code="INVALID_FILE_TYPE")
                )
        except serializers.ValidationError:
            raise
        except Exception:
            raise serializers.ValidationError(
                ErrorDetail("INVALID_FILE_TYPE", code="INVALID_FILE_TYPE")
            )
        finally:
            image.seek(0)

        return image
