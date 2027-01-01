"""Ports and use case of the notifications that the devices of the user receive."""

import datetime as dt
import logging
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum, auto
from typing import Protocol

from application.history import MessageHistory
from application.storage import StorageUnavailableError
from domain.device import Device, InterfaceLanguage

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Notification:
    """What the device shows. It can be read on a locked screen: nothing private."""

    title: str
    body: str


REVIEW_TEXT: Mapping[InterfaceLanguage, Notification] = {
    InterfaceLanguage.SPANISH: Notification(
        "Revisión del día", "Ya puedes ver cómo ha ido."
    ),
    InterfaceLanguage.ENGLISH: Notification("Review of the day", "See how it went."),
}
TEST_TEXT: Mapping[InterfaceLanguage, Notification] = {
    InterfaceLanguage.SPANISH: Notification(
        "Notificación de prueba", "Este dispositivo recibe las notificaciones."
    ),
    InterfaceLanguage.ENGLISH: Notification(
        "Test notification", "This device receives the notifications."
    ),
}


class Delivery(Enum):
    """What is known about a notification after trying to send it."""

    ACCEPTED = auto()
    GONE = auto()
    """The device no longer receives notifications."""
    NOT_SENT = auto()
    """It certainly did not leave, so trying again cannot repeat it."""
    UNKNOWN = auto()
    """It may have left."""


class DeviceNotFoundError(Exception):
    """The device is not registered, or no longer receives notifications."""


class NotificationNotSentError(Exception):
    """The push service did not confirm that it accepted a notification."""


@dataclass(frozen=True)
class Subscription:
    """A stored device. Its id can be in an address or a log, unlike its endpoint."""

    id: str
    device: Device


class SubscriptionRepository(Protocol):
    """Port: any place that can store the devices."""

    def all(self) -> list[Subscription]:
        """Return every device, in any order."""
        ...

    def register(self, device: Device, notified_for: dt.date | None) -> None:
        """Add a device, or update the keys and the language of a known one.

        `notified_for` is the day of the last review that a new device does not need.
        A known device keeps its own.
        """
        ...

    def claim(self, subscription_id: str, day: dt.date) -> bool:
        """Reserve the notification of a day. Only the first claim returns True."""
        ...

    def release(self, subscription_id: str, day: dt.date) -> None:
        """Undo the claim of a day, unless there is one of another day."""
        ...

    def remove(self, subscription_id: str) -> None:
        """Delete the device, if it exists."""
        ...


class Notifier(Protocol):
    """Port: any way to send a notification to a device."""

    def send(self, device: Device, notification: Notification) -> Delivery:
        """Send it once, and tell what is known about it instead of failing."""
        ...


class Notifications:
    """Decide which devices receive notifications and when."""

    def __init__(
        self,
        repository: SubscriptionRepository,
        notifier: Notifier,
        history: MessageHistory,
        now: Callable[[], dt.datetime],
    ) -> None:
        """Receive the ports and a clock in the time zone of the user."""
        self._repository = repository
        self._notifier = notifier
        self._history = history
        self._now = now

    def register(self, device: Device) -> None:
        """Add a device or update a known one.

        A new one does not receive the review of today if its message is already in
        the chat, because the user has just opened the app.
        """
        today = self._now().date()
        self._repository.register(
            device, today if self._history.has_review(today) else None
        )

    def remove(self, endpoint: str) -> None:
        """Forget a device, if it is registered."""
        subscription = self._find(endpoint)
        if subscription is not None:
            self._repository.remove(subscription.id)

    def test(self, endpoint: str) -> None:
        """Send a test to a device, which does not count as the one of a review.

        Raise DeviceNotFoundError or NotificationNotSentError if it was not accepted.
        """
        subscription = self._find(endpoint)
        if subscription is None:
            raise DeviceNotFoundError
        device = subscription.device
        delivery = self._notifier.send(device, TEST_TEXT[device.language])
        if delivery is Delivery.GONE:
            self._repository.remove(subscription.id)
            raise DeviceNotFoundError
        if delivery is not Delivery.ACCEPTED:
            raise NotificationNotSentError

    def notify_review(self, day: dt.date) -> None:
        """Tell every device that has not been told that the review of a day is ready.

        Every device is tried. Then NotificationNotSentError is raised if any failed,
        and another call only repeats what certainly did not leave.
        """
        results: Counter[str] = Counter()
        for subscription in self._repository.all():
            try:
                delivery = self._notify(subscription, day)
            except StorageUnavailableError:
                results["storage_failed"] += 1
                continue
            if delivery is not None:
                results[delivery.name.lower()] += 1
        logger.info(
            "Review notifications: %s",
            " ".join(f"{name}={count}" for name, count in results.items()) or "none",
        )
        if results.keys() - {"accepted", "gone"}:
            raise NotificationNotSentError

    def _notify(self, subscription: Subscription, day: dt.date) -> Delivery | None:
        """Notify a device, or return None if it does not need this review."""
        # Claimed before sending: a run that stops here loses one, but repeats none.
        if not self._repository.claim(subscription.id, day):
            return None
        device = subscription.device
        delivery = self._notifier.send(device, REVIEW_TEXT[device.language])
        if delivery is Delivery.NOT_SENT:
            self._repository.release(subscription.id, day)
        elif delivery is Delivery.GONE:
            self._repository.remove(subscription.id)
        return delivery

    def _find(self, endpoint: str) -> Subscription | None:
        return next(
            (
                subscription
                for subscription in self._repository.all()
                if subscription.device.endpoint == endpoint
            ),
            None,
        )
