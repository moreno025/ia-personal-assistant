"""HTTP adapter: the endpoints of the notifications of a device.

The address of a device travels in the body, never in the path, which is logged.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from application.notifications import (
    DeviceNotFoundError,
    NotificationNotSentError,
    Notifications,
)
from application.storage import StorageUnavailableError
from domain.device import Device, InterfaceLanguage, InvalidDeviceError


class KeyResponse(BaseModel):
    """What a browser needs to accept the notifications of this API."""

    public_key: str


class DeviceKeys(BaseModel):
    """The keys of a device, with the names that the browsers give them."""

    model_config = ConfigDict(extra="forbid")

    p256dh: str
    auth: str


class SubscribeRequest(BaseModel):
    """Body of POST /push/subscribe."""

    model_config = ConfigDict(extra="forbid")

    endpoint: str
    keys: DeviceKeys
    language: InterfaceLanguage


class DeviceRequest(BaseModel):
    """Body of the endpoints about a registered device."""

    model_config = ConfigDict(extra="forbid")

    endpoint: str


def create_push_router(notifications: Notifications, public_key: str) -> APIRouter:
    """Create the endpoints of the notifications, which do not check the session."""
    router = APIRouter(prefix="/push")

    @router.get("/key")
    def read_key() -> KeyResponse:
        return KeyResponse(public_key=public_key)

    @router.post("/subscribe", status_code=204)
    def subscribe(request: SubscribeRequest) -> None:
        """Register a device, or update the one that has that address."""
        with _http_errors():
            notifications.register(
                Device(
                    endpoint=request.endpoint,
                    p256dh=request.keys.p256dh,
                    auth=request.keys.auth,
                    language=request.language,
                )
            )

    @router.post("/unsubscribe", status_code=204)
    def unsubscribe(request: DeviceRequest) -> None:
        """Forget a device, even if it was not registered."""
        with _http_errors():
            notifications.remove(request.endpoint)

    @router.post("/test", status_code=204)
    def send_test(request: DeviceRequest) -> None:
        """Send a test to a registered device."""
        with _http_errors():
            notifications.test(request.endpoint)

    return router


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except InvalidDeviceError as error:
        raise HTTPException(422, str(error)) from error
    except DeviceNotFoundError as error:
        raise HTTPException(404, "The device is not registered") from error
    except NotificationNotSentError as error:
        raise HTTPException(503, "The notification was not sent") from error
    except StorageUnavailableError as error:
        raise HTTPException(503, "The devices are not available") from error
