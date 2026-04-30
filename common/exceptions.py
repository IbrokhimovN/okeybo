from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class OTPRateLimitExceeded(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "RATE_LIMIT_EXCEEDED"
    default_code = "RATE_LIMIT_EXCEEDED"


class OTPExpired(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "OTP_EXPIRED"
    default_code = "OTP_EXPIRED"


class OTPInvalid(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "OTP_INVALID"
    default_code = "OTP_INVALID"


class TooManyAttempts(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "TOO_MANY_ATTEMPTS"
    default_code = "TOO_MANY_ATTEMPTS"


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        if not isinstance(response.data, dict) or "detail" not in response.data:
            response.data = {"detail": response.data}

    return response
