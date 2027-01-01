"""Test that every place that stores the devices behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID, uuid4

import httpx
import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_subscriptions import MemorySubscriptions
from adapters.outbound.supabase_client import create_supabase_client
from adapters.outbound.supabase_subscriptions import SupabaseSubscriptions
from application.notifications import SubscriptionRepository
from domain.device import Device, InterfaceLanguage

MONDAY = dt.date(2030, 1, 14)
TUESDAY = dt.date(2030, 1, 15)
PHONE = Device(
    "https://web.push.apple.com/phone", "B" * 87, "A" * 22, InterfaceLanguage.SPANISH
)
DESKTOP = replace(
    PHONE,
    endpoint="https://wns2-par02p.notify.windows.com/w/?token=a%2b%3d",
    language=InterfaceLanguage.ENGLISH,
)


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def devices(request: pytest.FixtureRequest) -> SubscriptionRepository:
    if request.param == "memory":
        return MemorySubscriptions()
    user_id = request.getfixturevalue("new_user")()
    return SupabaseSubscriptions(request.getfixturevalue("supabase"), user_id)


def stored(devices: SubscriptionRepository, device: Device) -> str:
    """Return the id of a device."""
    return next(known.id for known in devices.all() if known.device == device)


def test_there_are_no_devices_at_first(devices: SubscriptionRepository) -> None:
    assert devices.all() == []


def test_every_value_is_kept(devices: SubscriptionRepository) -> None:
    devices.register(PHONE, None)
    devices.register(DESKTOP, None)

    found = {known.device.endpoint: known.device for known in devices.all()}
    assert found == {PHONE.endpoint: PHONE, DESKTOP.endpoint: DESKTOP}


def test_known_device_is_updated_and_keeps_its_last_review(
    devices: SubscriptionRepository,
) -> None:
    devices.register(PHONE, None)
    phone = stored(devices, PHONE)
    devices.claim(phone, MONDAY)
    changed = replace(
        PHONE, p256dh="C" * 87, auth="D" * 22, language=InterfaceLanguage.ENGLISH
    )

    devices.register(changed, None)

    assert [(known.id, known.device) for known in devices.all()] == [(phone, changed)]
    assert not devices.claim(phone, MONDAY)


def test_registering_a_known_device_does_not_mark_the_review(
    devices: SubscriptionRepository,
) -> None:
    devices.register(PHONE, None)

    devices.register(PHONE, MONDAY)

    assert devices.claim(stored(devices, PHONE), MONDAY)


def test_new_device_does_not_need_a_review_that_was_already_there(
    devices: SubscriptionRepository,
) -> None:
    devices.register(PHONE, MONDAY)
    phone = stored(devices, PHONE)

    assert not devices.claim(phone, MONDAY)
    assert devices.claim(phone, TUESDAY)


def test_only_the_first_claim_of_a_day_succeeds(
    devices: SubscriptionRepository,
) -> None:
    devices.register(PHONE, None)
    devices.register(DESKTOP, None)
    phone = stored(devices, PHONE)

    assert devices.claim(phone, MONDAY)
    assert not devices.claim(phone, MONDAY)
    assert devices.claim(stored(devices, DESKTOP), MONDAY)
    assert devices.claim(phone, TUESDAY)
    assert not devices.claim(phone, MONDAY)


def test_release_only_affects_its_day(devices: SubscriptionRepository) -> None:
    devices.register(PHONE, None)
    phone = stored(devices, PHONE)
    devices.claim(phone, TUESDAY)

    devices.release(phone, MONDAY)
    assert not devices.claim(phone, TUESDAY)

    devices.release(phone, TUESDAY)
    assert devices.claim(phone, TUESDAY)


def test_removed_device_is_gone_and_the_others_stay(
    devices: SubscriptionRepository,
) -> None:
    devices.register(PHONE, None)
    devices.register(DESKTOP, None)
    phone = stored(devices, PHONE)

    devices.remove(phone)
    devices.remove(phone)

    assert [known.device for known in devices.all()] == [DESKTOP]
    assert not devices.claim(phone, MONDAY)


@pytest.mark.database
def test_devices_of_another_user_are_not_read_or_changed(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseSubscriptions(supabase, new_user())
    other = SupabaseSubscriptions(supabase, new_user())
    owner.register(PHONE, None)
    phone = stored(owner, PHONE)

    assert other.all() == []
    assert not other.claim(phone, MONDAY)
    assert owner.claim(phone, MONDAY)
    other.release(phone, MONDAY)
    other.remove(phone)
    other.register(replace(PHONE, language=InterfaceLanguage.ENGLISH), None)

    assert [known.device for known in owner.all()] == [PHONE]
    assert not owner.claim(phone, MONDAY)


def test_address_of_a_device_is_never_in_a_url() -> None:
    urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        return httpx.Response(200, json=[])

    client = create_supabase_client(
        "https://project.example", "key", httpx.MockTransport(handler)
    )
    user_id = uuid4()
    devices = SupabaseSubscriptions(client, user_id)

    devices.register(PHONE, MONDAY)
    devices.all()
    devices.claim(str(uuid4()), MONDAY)
    devices.release(str(uuid4()), MONDAY)
    devices.remove(str(uuid4()))

    assert len(urls) == 6
    assert not any("apple" in url for url in urls)
    assert all(f"user_id=eq.{user_id}" in url for url in urls[2:])
