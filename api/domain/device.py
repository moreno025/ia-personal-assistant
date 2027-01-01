"""What a device that receives notifications is, and which ones are accepted."""

import re
from dataclasses import dataclass, field
from enum import StrEnum
from math import ceil

PUBLIC_KEY_BYTES = 65
AUTH_BYTES = 16

_SUBDOMAIN = r"(?:[a-z0-9-]+\.)+"
_PUSH_SERVICES = "|".join(
    [
        _SUBDOMAIN + r"push\.apple\.com",
        r"fcm\.googleapis\.com",
        _SUBDOMAIN + r"push\.services\.mozilla\.com",
        _SUBDOMAIN + r"notify\.windows\.com",
    ]
)
_ENDPOINT = re.compile(rf"https://(?:{_PUSH_SERVICES})/[!-~]+")


class InvalidDeviceError(Exception):
    """A device cannot be registered. The message never has its address or keys."""


class InterfaceLanguage(StrEnum):
    """Language of the interface, which each device chooses."""

    SPANISH = "es"
    ENGLISH = "en"


@dataclass(frozen=True)
class Device:
    """Where a notification is sent, and the keys that encrypt it."""

    endpoint: str = field(repr=False)
    p256dh: str = field(repr=False)
    auth: str = field(repr=False)
    language: InterfaceLanguage

    def __post_init__(self) -> None:
        if not _ENDPOINT.fullmatch(self.endpoint):
            raise InvalidDeviceError("The address is not of a known push service")
        if not _is_key(self.p256dh, PUBLIC_KEY_BYTES):
            raise InvalidDeviceError("The public key of the device is not valid")
        if not _is_key(self.auth, AUTH_BYTES):
            raise InvalidDeviceError("The secret of the device is not valid")


def _is_key(text: str, size: int) -> bool:
    """Tell whether a text is base64url, without padding, of that many bytes."""
    return re.fullmatch(rf"[A-Za-z0-9_-]{{{ceil(size * 8 / 6)}}}", text) is not None
