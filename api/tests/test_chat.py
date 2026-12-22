"""Test the chat use case with a fake model."""

import logging

import pytest

from application.chat import INSTRUCTIONS, Chat, IncompleteReplyError, ModelReply


class FakeModel:
    """Return a fixed reply and remember what it received."""

    def __init__(self, text: str = "Hola, ¿qué tal?", complete: bool = True) -> None:
        self.received: list[tuple[str, str]] = []
        self._reply = ModelReply(text, complete, input_tokens=50, output_tokens=20)

    def generate(self, instructions: str, message: str) -> ModelReply:
        self.received.append((instructions, message))
        return self._reply


def test_returns_the_reply_of_the_model() -> None:
    assert Chat(FakeModel()).reply("Hola") == "Hola, ¿qué tal?"


def test_each_message_is_sent_alone_with_the_instructions() -> None:
    model = FakeModel()
    chat = Chat(model)

    chat.reply("Me llamo Ana")
    chat.reply("¿Cómo me llamo?")

    assert model.received == [
        (INSTRUCTIONS, "Me llamo Ana"),
        (INSTRUCTIONS, "¿Cómo me llamo?"),
    ]


@pytest.mark.parametrize(
    ("text", "complete"), [("A medias", False), ("", True), (" \n", True)]
)
def test_unfinished_reply_is_rejected_but_its_tokens_are_logged(
    text: str, complete: bool, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    with pytest.raises(IncompleteReplyError):
        Chat(FakeModel(text, complete)).reply("Hola")

    assert "input_tokens=50 output_tokens=20" in caplog.text


def test_log_has_the_tokens_but_not_the_conversation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)

    Chat(FakeModel(text="respuesta privada")).reply("mensaje privado")

    assert "input_tokens=50 output_tokens=20" in caplog.text
    assert "privad" not in caplog.text
