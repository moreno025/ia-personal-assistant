"""Port of the AI model and the types it shares with the chat and its tools."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol


@dataclass(frozen=True)
class ToolDefinition:
    """What the model knows about a tool."""

    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    """A tool that the model asks to run, with arguments not validated yet."""

    id: str
    name: str
    arguments: object


@dataclass(frozen=True)
class ToolResult:
    """What the model receives after a call. `data_changed` is only for the chat."""

    call_id: str
    content: str
    is_error: bool = False
    data_changed: bool = False


@dataclass(frozen=True)
class UserMessage:
    """What the user writes."""

    text: str


@dataclass(frozen=True)
class ToolResults:
    """The results of all the calls of one reply, together."""

    results: tuple[ToolResult, ...]


@dataclass(frozen=True)
class ModelReply:
    """What a model returns.

    The outcome is `tools` if it waits for the results of its calls, and
    `incomplete` if it refused or was cut off. `provider_content` is the original
    response: only the adapter that created it can read it.
    """

    text: str
    outcome: Literal["finished", "tools", "incomplete"]
    input_tokens: int
    output_tokens: int
    tool_calls: tuple[ToolCall, ...] = ()
    provider_content: object = None


ConversationItem = UserMessage | ModelReply | ToolResults


class ReplyError(Exception):
    """There is no reply. `changes_saved` tells if a tool changed data before."""

    changes_saved = False


class ModelUnavailableError(ReplyError):
    """The model could not be reached or rejected the request."""


class ChatModel(Protocol):
    """Port: any AI model that can converse and ask for tools."""

    def generate(
        self,
        instructions: str,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
    ) -> ModelReply:
        """Continue the conversation, or raise ModelUnavailableError."""
        ...
