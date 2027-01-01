"""Test the endpoints of the notifications without starting a server."""

import datetime as dt
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.inbound.http_push import create_push_router
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_subscriptions import MemorySubscriptions
from application.notifications import (
    Delivery,
    Notification,
    Notifications,
    Subscription,
)
from application.storage import StorageUnavailableError
from domain.device import Device, InterfaceLanguage

NOW = dt.datetime(2030, 1, 16, 20, 0, tzinfo=dt.UTC)
ENDPOINT = "https://web.push.apple.com/phone"
PHONE: dict[str, Any] = {
    "endpoint": ENDPOINT,
    "keys": {"p256dh": "B" * 87, "auth": "A" * 22},
    "language": "es",
}


class FakeNotifier:
    def __init__(self, delivery: Delivery) -> None:
        self.delivery = delivery
        self.sent: list[str] = []

    def send(self, device: Device, notification: Notification) -> Delivery:
        self.sent.append(device.endpoint)
        return self.delivery


class BrokenSubscriptions(MemorySubscriptions):
    """Fail as if the database were not running."""

    def all(self) -> list[Subscription]:
        raise StorageUnavailableError("private cause")

    def register(self, device: Device, notified_for: dt.date | None) -> None:
        raise StorageUnavailableError("private cause")


class World:
    def __init__(
        self,
        delivery: Delivery = Delivery.ACCEPTED,
        devices: MemorySubscriptions | None = None,
    ) -> None:
        self.devices = devices or MemorySubscriptions()
        self.notifier = FakeNotifier(delivery)
        notifications = Notifications(
            self.devices, self.notifier, MemoryHistory(), lambda: NOW
        )
        app = FastAPI()
        app.include_router(create_push_router(notifications, "public-key"))
        self.client = TestClient(app)

    def post(self, action: str, body: dict[str, Any]) -> tuple[int, Any]:
        response = self.client.post(f"/push/{action}", json=body)
        return response.status_code, response.json() if response.content else None


def test_key_is_the_public_one() -> None:
    response = World().client.get("/push/key")

    assert (response.status_code, response.json()) == (
        200,
        {"public_key": "public-key"},
    )


def test_device_is_registered_and_updated() -> None:
    world = World()

    assert world.post("subscribe", PHONE) == (204, None)
    assert world.post("subscribe", PHONE | {"language": "en"}) == (204, None)

    assert [known.device for known in world.devices.all()] == [
        Device(ENDPOINT, "B" * 87, "A" * 22, InterfaceLanguage.ENGLISH)
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"endpoint": "https://192.168.1.10/phone"},
        {"endpoint": "https://push.apple.com.example.com/phone"},
        {"endpoint": None},
        {"keys": {"p256dh": "B" * 86, "auth": "A" * 22}},
        {"keys": {"p256dh": "B" * 87, "auth": "A" * 21}},
        {"keys": {"p256dh": "B" * 87}},
        {"language": "fr"},
        {"user_id": "another"},
    ],
)
def test_wrong_device_is_rejected_and_never_receives_a_request(
    change: dict[str, Any],
) -> None:
    world = World()

    status, _ = world.post("subscribe", PHONE | change)

    assert status == 422
    assert world.devices.all() == []
    assert world.notifier.sent == []


def test_device_is_removed_even_if_it_was_not_registered() -> None:
    world = World()
    world.post("subscribe", PHONE)

    assert world.post("unsubscribe", {"endpoint": ENDPOINT}) == (204, None)
    assert world.post("unsubscribe", {"endpoint": ENDPOINT}) == (204, None)

    assert world.devices.all() == []


@pytest.mark.parametrize(
    ("delivery", "expected"),
    [
        (Delivery.ACCEPTED, (204, None)),
        (Delivery.GONE, (404, {"detail": "The device is not registered"})),
        (Delivery.NOT_SENT, (503, {"detail": "The notification was not sent"})),
        (Delivery.UNKNOWN, (503, {"detail": "The notification was not sent"})),
    ],
)
def test_test_says_whether_it_was_sent(
    delivery: Delivery, expected: tuple[int, Any]
) -> None:
    world = World(delivery)
    world.post("subscribe", PHONE)

    assert world.post("test", {"endpoint": ENDPOINT}) == expected
    assert world.notifier.sent == [ENDPOINT]


def test_test_of_an_unknown_device_sends_nothing() -> None:
    world = World()

    status, _ = world.post("test", {"endpoint": ENDPOINT})

    assert status == 404
    assert world.notifier.sent == []


@pytest.mark.parametrize(
    ("action", "body"),
    [
        ("subscribe", PHONE),
        ("unsubscribe", {"endpoint": ENDPOINT}),
        ("test", {"endpoint": ENDPOINT}),
    ],
)
def test_devices_are_unavailable_without_the_database(
    action: str, body: dict[str, Any]
) -> None:
    world = World(devices=BrokenSubscriptions())

    assert world.post(action, body) == (
        503,
        {"detail": "The devices are not available"},
    )
