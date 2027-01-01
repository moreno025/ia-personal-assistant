"""Test what the push services receive, without sending anything."""

import json
import time
from base64 import urlsafe_b64encode
from collections.abc import Callable
from dataclasses import replace

import http_ece
import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from py_vapid import Vapid
from py_vapid.jwt import decode

from adapters.outbound.web_push import WebPush
from application.notifications import Delivery, Notification
from domain.device import Device, InterfaceLanguage

VAPID_KEY = "AQEB" * 10 + "AQE"
CONTACT = "https://app.example"
NOTIFICATION = Notification("Revisión del día", "Ya puedes ver cómo ha ido.")
SECRET = b"sixteen of bytes"
DEVICE_KEY = ec.generate_private_key(ec.SECP256R1())
TWELVE_HOURS = 43200

Handler = Callable[[httpx.Request], httpx.Response]


def encoded(content: bytes) -> str:
    return urlsafe_b64encode(content).decode().rstrip("=")


def public_point(key: ec.EllipticCurvePublicKey) -> str:
    return encoded(key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))


DEVICE = Device(
    "https://web.push.apple.com/private-address?token=a%2b",
    public_point(DEVICE_KEY.public_key()),
    encoded(SECRET),
    InterfaceLanguage.SPANISH,
)


def send(handler: Handler, device: Device = DEVICE) -> Delivery:
    push = WebPush(VAPID_KEY, CONTACT, httpx.MockTransport(handler))
    return push.send(device, NOTIFICATION)


def sent_request(device: Device = DEVICE) -> httpx.Request:
    """Send a notification and return the only request that was made."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(201)

    assert send(handler, device) is Delivery.ACCEPTED
    assert len(requests) == 1
    return requests[0]


def test_request_has_the_address_and_the_headers_of_the_standard() -> None:
    request = sent_request()

    assert request.method == "POST"
    assert str(request.url) == DEVICE.endpoint
    assert request.headers["TTL"] == str(TWELVE_HOURS)
    assert request.headers["Urgency"] == "high"
    assert request.headers["Content-Encoding"] == "aes128gcm"


@pytest.mark.parametrize(
    ("endpoint", "origin"),
    [
        (DEVICE.endpoint, "https://web.push.apple.com"),
        ("https://fcm.googleapis.com/fcm/send/a:b", "https://fcm.googleapis.com"),
    ],
)
def test_token_is_signed_for_that_service_and_lasts_twelve_hours(
    endpoint: str, origin: str
) -> None:
    request = sent_request(replace(DEVICE, endpoint=endpoint))

    schema, _, values = request.headers["Authorization"].partition(" ")
    parts = dict(value.split("=", 1) for value in values.split(","))
    claims = decode(parts["t"], parts["k"])
    assert schema == "vapid"
    assert parts["k"] == public_point(Vapid.from_raw(VAPID_KEY.encode()).public_key)
    assert claims["aud"] == origin
    assert claims["sub"] == CONTACT
    assert claims["exp"] == pytest.approx(time.time() + TWELVE_HOURS, abs=60)


def test_public_key_is_the_one_that_signs() -> None:
    authorization = sent_request().headers["Authorization"]

    assert authorization.endswith(f",k={WebPush(VAPID_KEY, CONTACT).public_key}")


def test_only_the_device_can_read_the_content() -> None:
    content = sent_request().content

    assert NOTIFICATION.title.encode() not in content
    read = http_ece.decrypt(content, private_key=DEVICE_KEY, auth_secret=SECRET)
    assert json.loads(read) == {
        "title": NOTIFICATION.title,
        "body": NOTIFICATION.body,
    }


@pytest.mark.parametrize(
    ("status", "delivery"),
    [
        (200, Delivery.ACCEPTED),
        (201, Delivery.ACCEPTED),
        (404, Delivery.GONE),
        (410, Delivery.GONE),
        (400, Delivery.NOT_SENT),
        (403, Delivery.NOT_SENT),
        (413, Delivery.NOT_SENT),
        (429, Delivery.NOT_SENT),
        (500, Delivery.NOT_SENT),
        (503, Delivery.NOT_SENT),
    ],
)
def test_each_answer_has_its_result(
    status: int, delivery: Delivery, caplog: pytest.LogCaptureFixture
) -> None:
    answer = httpx.Response(status, text="private reason")

    assert send(lambda _: answer) is delivery
    assert (f"status={status}" in caplog.text) is (delivery is Delivery.NOT_SENT)
    assert "private" not in caplog.text


def test_redirection_is_not_followed() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(307, headers={"Location": "https://127.0.0.1/"})

    assert send(handler) is Delivery.NOT_SENT
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("error", "delivery"),
    [
        (httpx.ConnectError, Delivery.NOT_SENT),
        (httpx.ConnectTimeout, Delivery.NOT_SENT),
        (httpx.ReadTimeout, Delivery.UNKNOWN),
        (httpx.WriteTimeout, Delivery.UNKNOWN),
        (httpx.ReadError, Delivery.UNKNOWN),
        (httpx.RemoteProtocolError, Delivery.UNKNOWN),
    ],
)
def test_connection_problem_tells_whether_it_may_have_left(
    error: type[httpx.TransportError],
    delivery: Delivery,
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        raise error("private cause", request=request)

    assert send(handler) is delivery
    assert len(requests) == 1
    assert error.__name__ in caplog.text
    assert "private" not in caplog.text


def test_key_that_cannot_encrypt_sends_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(201)

    device = replace(DEVICE, p256dh=encoded(b"\x04" + b"\x01" * 64))

    assert send(handler, device) is Delivery.NOT_SENT
    assert requests == []
    assert "private" not in caplog.text
    assert device.p256dh not in caplog.text
