"""Use case: answer a message with an AI model."""

import logging
from dataclasses import dataclass
from typing import Protocol

logger = logging.getLogger(__name__)

INSTRUCTIONS = """\
You are the personal assistant of a single user.

- Reply in Spanish, unless the user asks for another language.
- Be brief and direct. Use only the length that the question needs.
- Be honest: if you do not know something, or a plan is not realistic, say so \
tactfully.
- You cannot save, schedule or look up anything yet, and you do not remember \
previous messages. Never claim that you have done it.
"""


@dataclass(frozen=True)
class ModelReply:
    """What a model returns. `complete` is false if it refused or was cut off."""

    text: str
    complete: bool
    input_tokens: int
    output_tokens: int


class ModelUnavailableError(Exception):
    """The model could not be reached or rejected the request."""


class IncompleteReplyError(Exception):
    """The model answered, but not with a finished reply."""


class ChatModel(Protocol):
    """Port: any AI model that can answer a message."""

    def generate(self, instructions: str, message: str) -> ModelReply:
        """Answer a message, or raise ModelUnavailableError."""
        ...


class Chat:
    """Answer the messages of the user, each one on its own."""

    def __init__(self, model: ChatModel) -> None:
        self._model = model

    def reply(self, message: str) -> str:
        """Return the finished reply, or raise one of the errors of this module."""
        reply = self._model.generate(INSTRUCTIONS, message)
        logger.info(
            "Model reply: complete=%s input_tokens=%d output_tokens=%d",
            reply.complete,
            reply.input_tokens,
            reply.output_tokens,
        )
        if not reply.complete or not reply.text.strip():
            raise IncompleteReplyError
        return reply.text
