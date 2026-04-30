import secrets
import logging

from django.conf import settings
from django.core.cache import cache

from common.exceptions import OTPRateLimitExceeded, OTPExpired, OTPInvalid, TooManyAttempts

logger = logging.getLogger(__name__)

# Redis key helpers
_key_otp = lambda phone: f"otp:code:{phone}"
_key_rate = lambda phone: f"otp:rate:{phone}"
_key_attempts = lambda phone: f"otp:attempts:{phone}"


def generate_otp(phone: str) -> str:

    rate_key = _key_rate(phone)
    if cache.get(rate_key) is not None:
        raise OTPRateLimitExceeded()

    code = f"{secrets.randbelow(1_000_000):06d}"

    cache.set(_key_otp(phone), code, timeout=settings.OTP_TTL)
    cache.set(rate_key, 1, timeout=settings.OTP_RATE_LIMIT)
    cache.delete(_key_attempts(phone))

    logger.info("OTP generated for %s", phone)
    return code


def verify_otp(phone: str, code: str) -> bool:

    attempts_key = _key_attempts(phone)
    attempts = cache.get(attempts_key, 0)
    if attempts >= settings.OTP_MAX_ATTEMPTS:
        cache.delete(_key_otp(phone))
        raise TooManyAttempts()

    stored = cache.get(_key_otp(phone))
    if stored is None:
        raise OTPExpired()

    if stored != code:
        cache.set(attempts_key, attempts + 1, timeout=settings.OTP_TTL)
        raise OTPInvalid()
    cache.delete(_key_otp(phone))
    cache.delete(attempts_key)
    return True
