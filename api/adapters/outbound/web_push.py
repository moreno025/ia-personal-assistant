"""Outbound adapter: notifications sent with the Web Push standard."""

import json
import logging
import time
from base64 import urlsafe_b64encode

import httpx
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from py_vapid import Vapid
from pywebpush import WebPusher

from application.notifications import Delivery, Notification
from domain.device import Device

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10.0
LIFETIME_SECONDS = 12 * 60 * 60


class WebPush:
    """Implement the Notifier port for the push service of any browser."""

    def __init__(
        self,
        private_key: str,
        contact: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._vapid = Vapid.from_raw(private_key.encode())
        self._contact = contact
        self._client = httpx.Client(
            timeout=TIMEOUT_SECONDS, follow_redirects=False, transport=transport
        )

    @property
    def public_key(self) -> str:
        """Return the key that a browser needs to accept these notifications."""
        point = self._vapid.public_key.public_bytes(
            Encoding.X962, PublicFormat.UncompressedPoint
        )
        return urlsafe_b64encode(point).decode().rstrip("=")

    def send(self, device: Device, notification: Notification) -> Delivery:
        """Send it once, and tell what is known about it instead of failing."""
        # Only types and statuses are logged: a message can repeat the address.
        try:
            request = self._request(device, notification)
        except (ValueError, httpx.InvalidURL) as error:
            logger.error("Notification not prepared: %s", type(error).__name__)
            return Delivery.NOT_SENT
        try:
            response = self._client.send(request)
        except (httpx.ConnectError, httpx.ConnectTimeout) as error:
            logger.error("Push service not reached: %s", type(error).__name__)
            return Delivery.NOT_SENT
        except httpx.HTTPError as error:
            logger.error("Push service did not answer: %s", type(error).__name__)
            return Delivery.UNKNOWN
        if response.is_success:
            return Delivery.ACCEPTED
        if response.status_code in (httpx.codes.NOT_FOUND, httpx.codes.GONE):
            return Delivery.GONE
        logger.error("Notification rejected: status=%d", response.status_code)
        return Delivery.NOT_SENT

    def _request(self, device: Device, notification: Notification) -> httpx.Request:
        content = json.dumps({"title": notification.title, "body": notification.body})
        keys = {"p256dh": device.p256dh, "auth": device.auth}
        pusher = WebPusher({"endpoint": device.endpoint, "keys": keys})
        scheme, _, host = device.endpoint.split("/")[:3]
        token = self._vapid.sign(
            {
                "aud": f"{scheme}//{host}",
                "sub": self._contact,
                "exp": int(time.time()) + LIFETIME_SECONDS,
            }
        )
        return self._client.build_request(
            "POST",
            device.endpoint,
            content=pusher.encode(content.encode())["body"],
            headers={
                **token,
                "Content-Encoding": "aes128gcm",
                "Content-Type": "application/octet-stream",
                "TTL": str(LIFETIME_SECONDS),
                "Urgency": "high",
            },
        )
