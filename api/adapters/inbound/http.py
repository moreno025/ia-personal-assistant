"""HTTP adapter: the FastAPI application and its endpoints."""

import datetime as dt
import logging
from collections.abc import Iterator
from queue import SimpleQueue
from threading import Thread
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from adapters.inbound.http_memories import create_memories_router
from adapters.inbound.http_phrases import create_phrases_router
from adapters.inbound.http_push import create_push_router
from adapters.inbound.http_settings import create_settings_router
from adapters.inbound.http_tasks import create_tasks_router
from application.access import (
    Access,
    ForbiddenUserError,
    InvalidSessionError,
    SessionsUnavailableError,
)
from application.chat import Chat, ChatEvent, IncompleteReplyError, TextWritten
from application.memories import Memories
from application.model import DataUnavailableError, ReplyError
from application.notifications import Notifications
from application.phrases import Phrases
from application.settings import Preferences
from application.tasks import Tasks
from domain.day_plan import DayPlan

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    """Body of POST /chat."""

    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=4000)


class PlanEntryResponse(BaseModel):
    """A task of a plan. It has no duration if a fixed task has none."""

    title: str
    time: str
    duration_minutes: int | None
    fixed: bool
    duration_proposed: bool


class PlanResponse(BaseModel):
    """A proposed plan, as the user sees it."""

    date: dt.date
    start: str
    end: str
    entries: list[PlanEntryResponse]


class MessageResponse(BaseModel):
    """A stored message, as the user sees it."""

    role: Literal["user", "assistant"]
    text: str
    created_at: dt.datetime
    awaits_deletion: bool
    plan: PlanResponse | None
    review: bool


class TextEvent(BaseModel):
    """A piece of the text that the model is writing."""

    type: Literal["text"] = "text"
    text: str


class DiscardEvent(BaseModel):
    """The text sent so far is not part of the reply."""

    type: Literal["discard"] = "discard"


class DoneEvent(BaseModel):
    """The end of a finished reply, with its complete text."""

    type: Literal["done"] = "done"
    reply: str
    created_at: dt.datetime
    awaits_deletion: bool
    plan: PlanResponse | None


class ErrorEvent(BaseModel):
    """The end of a message without a finished reply."""

    type: Literal["error"] = "error"
    code: Literal["unavailable", "incomplete"]
    changes_saved: bool


StreamEvent = TextEvent | DiscardEvent | DoneEvent | ErrorEvent


def _to_plan_response(plan: DayPlan | None) -> PlanResponse | None:
    if plan is None:
        return None
    return PlanResponse(
        date=plan.date,
        start=f"{plan.start:%H:%M}",
        end=f"{plan.end:%H:%M}",
        entries=[
            PlanEntryResponse(
                title=entry.title,
                time=f"{entry.time:%H:%M}",
                duration_minutes=entry.duration_minutes,
                fixed=entry.fixed,
                duration_proposed=entry.duration_proposed,
            )
            for entry in plan.entries
        ],
    )


def _start_reply(chat: Chat, message: str) -> Iterator[str]:
    """Answer in a thread, which finishes even if nobody reads the lines."""
    events: SimpleQueue[StreamEvent] = SimpleQueue()

    def send(event: ChatEvent) -> None:
        events.put(
            TextEvent(text=event.text)
            if isinstance(event, TextWritten)
            else DiscardEvent()
        )

    def answer() -> None:
        last: StreamEvent = ErrorEvent(code="unavailable", changes_saved=True)
        try:
            reply = chat.reply(message, send)
            last = DoneEvent(
                reply=reply.text,
                created_at=reply.created_at.astimezone(dt.UTC),
                awaits_deletion=reply.awaits_deletion,
                plan=_to_plan_response(reply.plan),
            )
        except ReplyError as error:
            last = ErrorEvent(
                code="incomplete"
                if isinstance(error, IncompleteReplyError)
                else "unavailable",
                changes_saved=error.changes_saved,
            )
        finally:
            events.put(last)

    def lines() -> Iterator[str]:
        while True:
            event = events.get()
            yield event.model_dump_json() + "\n"
            if isinstance(event, DoneEvent | ErrorEvent):
                return

    Thread(target=answer, name="chat-reply").start()
    return lines()


bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def _not_authenticated() -> HTTPException:
    return HTTPException(401, "Not authenticated", {"WWW-Authenticate": "Bearer"})


def create_app(
    docs_enabled: bool,
    chat: Chat,
    access: Access,
    tasks: Tasks,
    preferences: Preferences,
    memories: Memories,
    phrases: Phrases,
    notifications: Notifications,
    push_public_key: str,
) -> FastAPI:
    """Create the application. Every endpoint of `private` requires a session."""

    def require_access(credentials: Credentials) -> None:
        if credentials is None:
            logger.warning("Access rejected: no token")
            raise _not_authenticated()
        try:
            access.check(credentials.credentials)
        except InvalidSessionError as error:
            raise _not_authenticated() from error
        except ForbiddenUserError as error:
            logger.warning("Access rejected: another user")
            raise HTTPException(403, "Not allowed") from error
        except SessionsUnavailableError as error:
            raise HTTPException(503, "The session cannot be checked") from error

    app = FastAPI(
        title="IA Personal Assistant",
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    private = APIRouter(dependencies=[Depends(require_access)])

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @private.post("/chat", response_class=StreamingResponse)
    def send_message(request: ChatRequest) -> StreamingResponse:
        """Answer with one JSON event per line, which ends with `done` or `error`."""
        return StreamingResponse(
            _start_reply(chat, request.message), media_type="application/x-ndjson"
        )

    @private.get("/messages")
    def read_messages() -> list[MessageResponse]:
        try:
            messages = chat.recent_messages()
        except DataUnavailableError as error:
            raise HTTPException(503, "The messages are not available") from error
        return [
            MessageResponse(
                role=message.role,
                text=message.text,
                created_at=message.created_at.astimezone(dt.UTC),
                awaits_deletion=bool(message.deletion_requests),
                plan=_to_plan_response(message.plan),
                review=message.review_date is not None,
            )
            for message in messages
        ]

    private.include_router(create_tasks_router(tasks))
    private.include_router(create_settings_router(preferences))
    private.include_router(create_memories_router(memories))
    private.include_router(create_phrases_router(phrases))
    private.include_router(create_push_router(notifications, push_public_key))
    app.include_router(private)
    return app
