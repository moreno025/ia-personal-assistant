"""Port of the AI model and the types it shares with the chat and its tools."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol


@dataclass(frozen=True)
class Instructions:
    """What the model must follow, from what changes least to what changes most.

    The fixed part is the same in every request. `lasting` changes only now and then,
    so close requests can share it, and it can be empty.
    """

    fixed: str
    current: str
    lasting: str = ""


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
class AssistantMessage:
    """A reply to a previous message, only with its text."""

    text: str


@dataclass(frozen=True)
class ToolResults:
    """The results of all the calls of one reply, together."""

    results: tuple[ToolResult, ...]


@dataclass(frozen=True)
class ModelReply:
    """What a model returns.

    The outcome is `tools` if it waits for the results of its calls, and
    `incomplete` if it refused or was cut off. The input tokens are the total, also
    those read from the cache or written to it. `provider_content` is the original
    response: only the adapter that created it can read it.
    """

    text: str
    outcome: Literal["finished", "tools", "incomplete"]
    input_tokens: int
    output_tokens: int
    tool_calls: tuple[ToolCall, ...] = ()
    provider_content: object = None
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0


ConversationItem = UserMessage | AssistantMessage | ModelReply | ToolResults


class ReplyError(Exception):
    """There is no reply. `changes_saved` tells if a tool changed data before."""

    changes_saved = False


class DataUnavailableError(ReplyError):
    """The tasks, the memories or the conversation could not be read or saved."""


class ModelUnavailableError(ReplyError):
    """The model could not be reached or rejected the request."""


class ChatModel(Protocol):
    """Port: any AI model that can converse and ask for tools."""

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        """Continue the conversation, or raise ModelUnavailableError.

        `on_text` receives each piece of the text as soon as it is written.
        """
        ...
