"""Test who receives a notification, with a fake push service."""

import datetime as dt
import logging
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_subscriptions import MemorySubscriptions
from application.history import StoredMessage
from application.notifications import (
    REVIEW_TEXT,
    TEST_TEXT,
    Delivery,
    DeviceNotFoundError,
    Notification,
    NotificationNotSentError,
    Notifications,
)
from application.storage import StorageUnavailableError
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
    """Remember what it received, and answer the same unless a device has its own."""

    def __init__(self, delivery: Delivery = Delivery.ACCEPTED) -> None:
        self.delivery = delivery
        self.of_device: dict[str, Delivery] = {}
        self.sent: list[tuple[Device, Notification]] = []

    def send(self, device: Device, notification: Notification) -> Delivery:
        self.sent.append((device, notification))
        return self.of_device.get(device.endpoint, self.delivery)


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
    assert set(TEST_TEXT) == set(REVIEW_TEXT) == set(InterfaceLanguage)


def world_with_both(delivery: Delivery = Delivery.ACCEPTED) -> World:
    world = World(delivery)
    world.notifications.register(PHONE)
    world.notifications.register(DESKTOP)
    return world


def test_review_reaches_each_device_once_in_its_language() -> None:
    world = world_with_both()

    world.notifications.notify_review(TODAY)
    world.notifications.notify_review(TODAY)

    assert world.notifier.sent == [
        (PHONE, REVIEW_TEXT[InterfaceLanguage.SPANISH]),
        (DESKTOP, REVIEW_TEXT[InterfaceLanguage.ENGLISH]),
    ]


def test_review_without_devices_is_not_a_failure() -> None:
    world = World()

    world.notifications.notify_review(TODAY)

    assert world.notifier.sent == []


def test_only_what_did_not_leave_is_sent_again() -> None:
    world = world_with_both()
    world.notifier.of_device[PHONE.endpoint] = Delivery.NOT_SENT

    with pytest.raises(NotificationNotSentError):
        world.notifications.notify_review(TODAY)
    assert [device for device, _ in world.notifier.sent] == [PHONE, DESKTOP]

    world.notifier.of_device.clear()
    world.notifications.notify_review(TODAY)
    world.notifications.notify_review(TODAY)
    assert [device for device, _ in world.notifier.sent] == [PHONE, DESKTOP, PHONE]


def test_what_may_have_left_is_not_sent_again() -> None:
    world = world_with_both()
    world.notifier.of_device[PHONE.endpoint] = Delivery.UNKNOWN

    with pytest.raises(NotificationNotSentError):
        world.notifications.notify_review(TODAY)
    world.notifications.notify_review(TODAY)

    assert [device for device, _ in world.notifier.sent] == [PHONE, DESKTOP]


def test_device_that_is_gone_is_forgotten_without_failing() -> None:
    world = world_with_both()
    world.notifier.of_device[PHONE.endpoint] = Delivery.GONE

    world.notifications.notify_review(TODAY)

    assert [known.device for known in world.devices.all()] == [DESKTOP]


def test_storage_that_fails_with_a_device_does_not_stop_the_others(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    world = world_with_both()
    phone = world.devices.all()[0].id
    claim = world.devices.claim

    def fail_with_the_phone(subscription_id: str, day: dt.date) -> bool:
        if subscription_id == phone:
            raise StorageUnavailableError
        return claim(subscription_id, day)

    monkeypatch.setattr(world.devices, "claim", fail_with_the_phone)

    with pytest.raises(NotificationNotSentError):
        world.notifications.notify_review(TODAY)

    assert [device for device, _ in world.notifier.sent] == [DESKTOP]


def test_log_counts_the_results_without_any_address(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    world = world_with_both()
    world.notifier.of_device[PHONE.endpoint] = Delivery.NOT_SENT

    with pytest.raises(NotificationNotSentError):
        world.notifications.notify_review(TODAY)

    assert "Review notifications: not_sent=1 accepted=1" in caplog.text
    for private in ("https", PHONE.p256dh, PHONE.auth):
        assert private not in caplog.text
