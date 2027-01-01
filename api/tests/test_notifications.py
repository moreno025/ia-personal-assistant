"""Test who receives a notification, with a fake push service."""

import datetime as dt
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_subscriptions import MemorySubscriptions
from application.history import StoredMessage
from application.notifications import (
    TEST_TEXT,
    Delivery,
    DeviceNotFoundError,
    Notification,
    NotificationNotSentError,
    Notifications,
)
from domain.device import Device, InterfaceLanguage

NIGHT = dt.datetime(2030, 1, 16, 22, 40, tzinfo=ZoneInfo("Europe/Madrid"))
TODAY = NIGHT.date()
TOMORROW = TODAY + dt.timedelta(days=1)
PHONE = Device(
    "https://web.push.apple.com/phone", "B" * 87, "A" * 22, InterfaceLanguage.SPANISH
)
DESKTOP = replace(
    PHONE,
    endpoint="https://fcm.googleapis.com/fcm/send/desktop",
    language=InterfaceLanguage.ENGLISH,
)


class FakeNotifier:
    """Remember what it received, and answer the same for every device."""

    def __init__(self, delivery: Delivery = Delivery.ACCEPTED) -> None:
        self.delivery = delivery
        self.sent: list[tuple[Device, Notification]] = []

    def send(self, device: Device, notification: Notification) -> Delivery:
        self.sent.append((device, notification))
        return self.delivery


class World:
    """Everything that the notifications read and write."""

    def __init__(self, delivery: Delivery = Delivery.ACCEPTED) -> None:
        self.devices = MemorySubscriptions()
        self.notifier = FakeNotifier(delivery)
        self.history = MemoryHistory()
        self.notifications = Notifications(
            self.devices, self.notifier, self.history, lambda: NIGHT
        )

    def store_review(self, day: dt.date = TODAY) -> None:
        self.history.add_review(
            StoredMessage("assistant", "Review", NIGHT, review_date=day)
        )

    def claim(self, device: Device, day: dt.date = TODAY) -> bool:
        id = next(known.id for known in self.devices.all() if known.device == device)
        return self.devices.claim(id, day)


def test_device_registered_before_the_review_receives_it() -> None:
    world = World()
    world.store_review(TODAY - dt.timedelta(days=1))

    world.notifications.register(PHONE)

    assert world.claim(PHONE)


def test_device_registered_after_the_review_waits_for_the_next_one() -> None:
    world = World()
    world.store_review()

    world.notifications.register(PHONE)

    assert not world.claim(PHONE)
    assert world.claim(PHONE, TOMORROW)


def test_known_device_still_receives_the_review_after_opening_the_app() -> None:
    world = World()
    world.notifications.register(PHONE)
    world.store_review()
    changed = replace(PHONE, language=InterfaceLanguage.ENGLISH)

    world.notifications.register(changed)

    assert world.claim(changed)


def test_known_device_does_not_receive_the_review_twice() -> None:
    world = World()
    world.notifications.register(PHONE)
    world.store_review()
    world.claim(PHONE)

    world.notifications.register(PHONE)

    assert not world.claim(PHONE)


def test_only_the_given_device_is_removed() -> None:
    world = World()
    world.notifications.register(PHONE)
    world.notifications.register(DESKTOP)

    world.notifications.remove(PHONE.endpoint)
    world.notifications.remove(PHONE.endpoint)

    assert [known.device for known in world.devices.all()] == [DESKTOP]


@pytest.mark.parametrize("device", [PHONE, DESKTOP])
def test_test_only_reaches_its_device_in_its_language(device: Device) -> None:
    world = World()
    world.notifications.register(PHONE)
    world.notifications.register(DESKTOP)

    world.notifications.test(device.endpoint)

    assert world.notifier.sent == [(device, TEST_TEXT[device.language])]


def test_test_does_not_count_as_the_one_of_the_review() -> None:
    world = World()
    world.notifications.register(PHONE)

    world.notifications.test(PHONE.endpoint)

    assert world.claim(PHONE)


def test_test_of_an_unknown_device_sends_nothing() -> None:
    world = World()
    world.notifications.register(DESKTOP)

    with pytest.raises(DeviceNotFoundError):
        world.notifications.test(PHONE.endpoint)

    assert world.notifier.sent == []


def test_test_forgets_a_device_that_is_gone() -> None:
    world = World(Delivery.GONE)
    world.notifications.register(PHONE)

    with pytest.raises(DeviceNotFoundError):
        world.notifications.test(PHONE.endpoint)

    assert world.devices.all() == []


@pytest.mark.parametrize("delivery", [Delivery.NOT_SENT, Delivery.UNKNOWN])
def test_test_that_is_not_confirmed_fails_and_keeps_the_device(
    delivery: Delivery,
) -> None:
    world = World(delivery)
    world.notifications.register(PHONE)

    with pytest.raises(NotificationNotSentError):
        world.notifications.test(PHONE.endpoint)

    assert [known.device for known in world.devices.all()] == [PHONE]


def test_every_language_of_the_interface_has_its_text() -> None:
    assert set(TEST_TEXT) == set(InterfaceLanguage)
