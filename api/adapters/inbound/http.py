"""HTTP adapter: the FastAPI application and its endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from application.access import (
    Access,
    ForbiddenUserError,
    InvalidSessionError,
    SessionsUnavailableError,
)
from application.chat import Chat, IncompleteReplyError
from application.model import (
    DataUnavailableError,
    ModelUnavailableError,
    ReplyError,
)

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    """Body of POST /chat."""

    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    """Successful response of POST /chat."""

    reply: str


CHANGES_SAVED = (
    "The assistant failed after saving changes. Check your tasks before trying again"
)


def _http_error(status: int, detail: str, error: ReplyError) -> HTTPException:
    return HTTPException(status, CHANGES_SAVED if error.changes_saved else detail)


bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def _not_authenticated() -> HTTPException:
    return HTTPException(401, "Not authenticated", {"WWW-Authenticate": "Bearer"})


def create_app(docs_enabled: bool, chat: Chat, access: Access) -> FastAPI:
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

    @private.post("/chat")
    def send_message(request: ChatRequest) -> ChatResponse:
        try:
            return ChatResponse(reply=chat.reply(request.message))
        except (ModelUnavailableError, DataUnavailableError) as error:
            raise _http_error(503, "The assistant is not available", error) from error
        except IncompleteReplyError as error:
            raise _http_error(502, "The assistant could not finish", error) from error

    app.include_router(private)
    return app
