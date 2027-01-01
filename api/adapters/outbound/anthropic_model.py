"""Outbound adapter: replies written by the models of Anthropic."""

import logging
from collections.abc import Callable, Iterable, Sequence
from typing import Literal, cast

from anthropic import (
    Anthropic,
    APIError,
    APIStatusError,
    DefaultHttpxClient,
    omit,
)
from anthropic.types import (
    ContentBlockParam,
    Message,
    MessageParam,
    TextBlockParam,
    ToolParam,
)

from application.model import (
    AssistantMessage,
    ConversationItem,
    Instructions,
    ModelReply,
    ModelUnavailableError,
    ToolCall,
    ToolDefinition,
    ToolResults,
    UserMessage,
)

logger = logging.getLogger(__name__)

BASE_URL = "https://api.anthropic.com"
MAX_TOKENS = 4096
TIMEOUT_SECONDS = 60.0
MAX_RETRIES = 1


class AnthropicModel:
    """Implement the ChatModel port with the Anthropic SDK."""

    def __init__(
        self,
        api_key: str,
        model: str,
        http_client: DefaultHttpxClient | None = None,
    ) -> None:
        # Without base_url, the SDK would send the key to ANTHROPIC_BASE_URL.
        self._client = Anthropic(
            api_key=api_key,
            base_url=BASE_URL,
            timeout=TIMEOUT_SECONDS,
            max_retries=MAX_RETRIES,
            http_client=http_client,
        )
        self._model = model

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        """Continue the conversation, or raise ModelUnavailableError."""
        response: Message | None = None
        try:
            with self._client.messages.stream(
                model=self._model,
                max_tokens=MAX_TOKENS,
                output_config={"effort": "low"},
                system=_system_param(instructions),
                # The mark of the conversation, which only this message uses.
                cache_control={"type": "ephemeral"},
                tools=[_tool_param(tool) for tool in tools] or omit,
                messages=[_message_param(item) for item in conversation],
            ) as stream:
                for event in stream:
                    if event.type == "message_start":
                        # The SDK completes this same object with each event.
                        response = stream.current_message_snapshot
                    elif event.type == "text":
                        on_text(event.text)
        except APIStatusError as error:
            logger.error(
                "Model request rejected: status=%d type=%s request_id=%s message=%s",
                error.status_code,
                error.type,
                error.request_id,
                error.message,
            )
            _log_unfinished(response)
            raise ModelUnavailableError from error
        except APIError as error:
            logger.error(
                "Model request failed: %s: %s", type(error).__name__, error.message
            )
            _log_unfinished(response)
            raise ModelUnavailableError from error
        except ValueError as error:
            # Its message can contain the arguments of a tool, which are private.
            logger.error("Model response not valid: %s", type(error).__name__)
            _log_unfinished(response)
            raise ModelUnavailableError from error
        if response is None or response.stop_reason is None:
            logger.error("Model response ended before it was finished")
            _log_unfinished(response)
            raise ModelUnavailableError

        outcome = _outcome(response.stop_reason)
        input_tokens, cache_read, cache_write = _input_tokens(response)
        return ModelReply(
            text="".join(
                block.text for block in response.content if block.type == "text"
            ),
            outcome=outcome,
            input_tokens=input_tokens,
            output_tokens=response.usage.output_tokens,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
            # The calls of an unfinished response can be cut off.
            tool_calls=tuple(
                ToolCall(block.id, block.name, block.input)
                for block in response.content
                if block.type == "tool_use" and outcome == "tools"
            ),
            provider_content=response.content,
        )


def _input_tokens(response: Message) -> tuple[int, int, int]:
    """Return the total, those read from the cache and those written to it."""
    usage = response.usage
    read = usage.cache_read_input_tokens or 0
    written = usage.cache_creation_input_tokens or 0
    return usage.input_tokens + read + written, read, written


def _log_unfinished(response: Message | None) -> None:
    if response is None:
        return
    input_tokens, cache_read, cache_write = _input_tokens(response)
    logger.info(
        "Unfinished model response: input_tokens=%d output_tokens=%d "
        "cache_read_tokens=%d cache_write_tokens=%d",
        input_tokens,
        response.usage.output_tokens,
        cache_read,
        cache_write,
    )


def _outcome(stop_reason: str | None) -> Literal["finished", "tools", "incomplete"]:
    if stop_reason == "end_turn":
        return "finished"
    if stop_reason == "tool_use":
        return "tools"
    return "incomplete"


def _system_param(instructions: Instructions) -> list[TextBlockParam]:
    """Write the instructions with a cache mark after each part that is repeated.

    The first mark also covers the tools. The provider rejects an empty block.
    """
    repeated: list[TextBlockParam] = [
        {"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}
        for text in (instructions.fixed, instructions.lasting)
        if text
    ]
    return [*repeated, {"type": "text", "text": instructions.current}]


def _tool_param(tool: ToolDefinition) -> ToolParam:
    return {
        "name": tool.name,
        "description": tool.description,
        "input_schema": tool.input_schema,
        "strict": True,
    }


def _message_param(item: ConversationItem) -> MessageParam:
    match item:
        case UserMessage():
            return {"role": "user", "content": item.text}
        case AssistantMessage():
            return {"role": "assistant", "content": item.text}
        case ModelReply():
            # The provider requires its own response back without changes.
            content = cast(Iterable[ContentBlockParam], item.provider_content)
            return {"role": "assistant", "content": content}
        case ToolResults():
            return {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": result.call_id,
                        "content": result.content,
                        "is_error": result.is_error,
                    }
                    for result in item.results
                ],
            }
