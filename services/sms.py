from abc import ABC, abstractmethod
import json
import logging
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


class BaseSMSService(ABC):
    @abstractmethod
    def send(self, phone: str, message: str) -> None: ...


class FakeSMSService(BaseSMSService):

    def send(self, phone: str, message: str) -> None:
        logger.info("[FAKE SMS] → %s | %s", phone, message)
        print(f"\n[FAKE SMS] → {phone}\n{message}\n")


class TelegramSMSService(BaseSMSService):

    def send(self, phone: str, message: str) -> None:
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = json.dumps({
            "chat_id": settings.TELEGRAM_CHAT_ID,
            "text": f"{phone}\n{message}",
        }).encode()
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req)
        except Exception as e:
            logger.error("[TELEGRAM] Failed to send message: %s", e)
            print(f"[TELEGRAM ERROR] {e} | {phone}: {message}")


class TwilioSMSService(BaseSMSService):
    def __init__(self):
        try:
            from twilio.rest import Client
        except ImportError as exc:
            raise ImportError("Install twilio: pip install twilio") from exc

        self._client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        self._from = settings.TWILIO_FROM_NUMBER

    def send(self, phone: str, message: str) -> None:
        self._client.messages.create(body=message, from_=self._from, to=phone)


def get_sms_service() -> BaseSMSService:
    if settings.SMS_FAKE_MODE:
        return FakeSMSService()
    if getattr(settings, "TELEGRAM_BOT_TOKEN", None):
        return TelegramSMSService()
    return TwilioSMSService()
