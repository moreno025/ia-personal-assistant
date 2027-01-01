"""Test which devices can receive notifications."""

from base64 import urlsafe_b64encode

import pytest

from domain.device import Device, InterfaceLanguage, InvalidDeviceError


def encoded(size: int) -> str:
    return urlsafe_b64encode(b"\x04" * size).decode().rstrip("=")


ENDPOINT = "https://web.push.apple.com/invented"
P256DH = encoded(65)
AUTH = encoded(16)


def device(endpoint: str = ENDPOINT, p256dh: str = P256DH, auth: str = AUTH) -> Device:
    return Device(endpoint, p256dh, auth, InterfaceLanguage.SPANISH)


@pytest.mark.parametrize(
    "endpoint",
    [
        ENDPOINT,
        "https://fcm.googleapis.com/fcm/send/invented:APA91b_x-y",
        "https://updates.push.services.mozilla.com/wpush/v2/invented",
        "https://wns2-par02p.notify.windows.com/w/?token=invented%2b%3d",
    ],
)
def test_known_push_services_are_accepted(endpoint: str) -> None:
    assert device(endpoint).endpoint == endpoint


@pytest.mark.parametrize(
    "endpoint",
    [
        "",
        "http://web.push.apple.com/invented",
        "https://web.push.apple.com:8443/invented",
        "https://user@web.push.apple.com/invented",
        "https://web.push.apple.com@example.com/invented",
        "https://push.apple.com.example.com/invented",
        "https://evilpush.apple.com/invented",
        "https://evil-fcm.googleapis.com/invented",
        "https://storage.googleapis.com/invented",
        "https://example.com/web.push.apple.com/invented",
        "https://example.com\\.push.apple.com/invented",
        "https://example.com#.push.apple.com/invented",
        "https://127.0.0.1/invented",
        "https://192.168.1.10/invented",
        "https://[::1]/invented",
        "https://localhost/invented",
        "https://web.push.apple.com/invented\n",
        "https://web.push.apple.com/",
    ],
)
def test_any_other_address_is_rejected_without_revealing_it(endpoint: str) -> None:
    with pytest.raises(InvalidDeviceError) as error:
        device(endpoint)

    assert str(error.value) == "The address is not of a known push service"


@pytest.mark.parametrize(
    "key", ["", encoded(64), encoded(66), P256DH[:-1] + "+", P256DH + "=", AUTH]
)
def test_wrong_public_key_is_rejected(key: str) -> None:
    with pytest.raises(InvalidDeviceError, match="public key"):
        device(p256dh=key)


@pytest.mark.parametrize(
    "secret", ["", encoded(15), encoded(17), AUTH[:-1] + "+", AUTH + "==", P256DH]
)
def test_wrong_secret_is_rejected(secret: str) -> None:
    with pytest.raises(InvalidDeviceError, match="secret"):
        device(auth=secret)


def test_printing_a_device_does_not_show_its_address_or_keys() -> None:
    assert repr(device()) == "Device(language=<InterfaceLanguage.SPANISH: 'es'>)"
