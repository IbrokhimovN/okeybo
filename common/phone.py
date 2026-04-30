import phonenumbers
from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail


def normalize_phone(raw: str) -> str:

    try:
        parsed = phonenumbers.parse(raw, None)
        if not phonenumbers.is_valid_number(parsed):
            raise ValueError
    except (phonenumbers.NumberParseException, ValueError):
        raise serializers.ValidationError(
            ErrorDetail("INVALID_PHONE_NUMBER", code="INVALID_PHONE_NUMBER")
        )

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
