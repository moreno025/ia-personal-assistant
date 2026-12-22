"""Outbound adapter: replies written by the models of Anthropic."""

import logging
from collections.abc import Iterable, Sequence
from typing import Literal, cast

from anthropic import Anthropic, APIError, APIStatusError, DefaultHttpxClient
from anthropic.types import ContentBlockParam, MessageParam, ToolParam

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
    ) -> ModelReply:
        """Continue the conversation, or raise ModelUnavailableError."""
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=MAX_TOKENS,
                output_config={"effort": "low"},
                # The first mark covers the tools and the fixed text, and lasts between
                # messages. The second one covers the conversation of this message.
                system=[
                    {
                        "type": "text",
                        "text": instructions.fixed,
                        "cache_control": {"type": "ephemeral"},
                    },
                    {"type": "text", "text": instructions.current},
                ],
                cache_control={"type": "ephemeral"},
                tools=[_tool_param(tool) for tool in tools],
                messages=[_message_param(item) for item in conversation],
            )
        except APIStatusError as error:
            logger.error(
                "Model request rejected: status=%d type=%s request_id=%s message=%s",
                error.status_code,
                error.type,
                error.request_id,
                error.message,
            )
            raise ModelUnavailableError from error
        except APIError as error:
            logger.error(
                "Model request failed: %s: %s", type(error).__name__, error.message
            )
            raise ModelUnavailableError from error

        outcome = _outcome(response.stop_reason)
        usage = response.usage
        cache_read = usage.cache_read_input_tokens or 0
        cache_write = usage.cache_creation_input_tokens or 0
        return ModelReply(
            text="".join(
                block.text for block in response.content if block.type == "text"
            ),
            outcome=outcome,
            input_tokens=usage.input_tokens + cache_read + cache_write,
            output_tokens=usage.output_tokens,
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


def _outcome(stop_reason: str | None) -> Literal["finished", "tools", "incomplete"]:
    if stop_reason == "end_turn":
        return "finished"
    if stop_reason == "tool_use":
        return "tools"
    return "incomplete"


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
