"""Outbound adapter: devices kept in memory, for tests."""

import datetime as dt
from uuid import uuid4

from application.notifications import Subscription
from domain.device import Device


class MemorySubscriptions:
    """Implement the SubscriptionRepository port with dictionaries."""

    def __init__(self) -> None:
        self._devices: dict[str, Device] = {}
        self._notified_for: dict[str, dt.date | None] = {}

    def all(self) -> list[Subscription]:
        """Return every device, in any order."""
        return [Subscription(id, device) for id, device in self._devices.items()]

    def register(self, device: Device, notified_for: dt.date | None) -> None:
        """Add a device, or update the keys and the language of a known one."""
        for id, known in self._devices.items():
            if known.endpoint == device.endpoint:
                self._devices[id] = device
                return
        new_id = str(uuid4())
        self._devices[new_id] = device
        self._notified_for[new_id] = notified_for

    def claim(self, subscription_id: str, day: dt.date) -> bool:
        """Reserve the notification of a day. Only the first claim returns True."""
        if subscription_id not in self._devices:
            return False
        last = self._notified_for[subscription_id]
        if last is not None and last >= day:
            return False
        self._notified_for[subscription_id] = day
        return True

    def release(self, subscription_id: str, day: dt.date) -> None:
        """Undo the claim of a day, unless there is one of another day."""
        if self._notified_for.get(subscription_id) == day:
            self._notified_for[subscription_id] = None

    def remove(self, subscription_id: str) -> None:
        """Delete the device, if it exists."""
        self._devices.pop(subscription_id, None)
        self._notified_for.pop(subscription_id, None)
