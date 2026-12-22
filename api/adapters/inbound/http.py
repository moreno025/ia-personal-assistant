"""HTTP adapter: the FastAPI application and its endpoints."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from application.chat import Chat, IncompleteReplyError
from application.model import (
    DataUnavailableError,
    ModelUnavailableError,
    ReplyError,
)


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


def create_app(docs_enabled: bool, chat: Chat) -> FastAPI:
    """Create the application with its endpoints."""
    app = FastAPI(
        title="IA Personal Assistant",
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat")
    def send_message(request: ChatRequest) -> ChatResponse:
        try:
            return ChatResponse(reply=chat.reply(request.message))
        except (ModelUnavailableError, DataUnavailableError) as error:
            raise _http_error(503, "The assistant is not available", error) from error
        except IncompleteReplyError as error:
            raise _http_error(502, "The assistant could not finish", error) from error

    return app
