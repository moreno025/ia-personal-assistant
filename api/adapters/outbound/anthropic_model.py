"""Outbound adapter: replies written by the models of Anthropic."""

import logging

from anthropic import Anthropic, APIError, APIStatusError, DefaultHttpxClient

from application.chat import ModelReply, ModelUnavailableError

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

    def generate(self, instructions: str, message: str) -> ModelReply:
        """Answer a message, or raise ModelUnavailableError."""
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=MAX_TOKENS,
                output_config={"effort": "low"},
                system=instructions,
                messages=[{"role": "user", "content": message}],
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

        return ModelReply(
            text="".join(
                block.text for block in response.content if block.type == "text"
            ),
            complete=response.stop_reason == "end_turn",
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
