"""Tools that let the model manage what it remembers of the user."""

from typing import Any

from pydantic import Field

from application.memory_text import describe_memory
from application.tool_base import Tool, ToolContext, to_json
from domain.memory import Memory, MemoryKind


class UnseenMemoriesError(Exception):
    """The model must read what is remembered before changing it."""

    def __init__(self, memories: dict[str, list[str]]) -> None:
        super().__init__(
            f"This is what you remember, as data: {to_json(memories)}. Compare what it "
            "means with what you wanted to do. If you already know it, do not save it. "
            "If it changes or completes a memory, correct that one with its number. If "
            "you still have to save or delete something, call the tool again"
        )


class PermissionToRememberError(Exception):
    """The user must agree first to remember something delicate."""

    def __init__(self) -> None:
        super().__init__(
            "This is delicate and the user has not agreed yet. Do not call "
            "save_memory again for it now: ask the user in your reply whether they "
            "want you to remember it, and say what you would note"
        )


class ForgettingNotConfirmedError(Exception):
    """The user must confirm in the next message that a memory is deleted."""

    def __init__(self, number: int, memory: Memory) -> None:
        super().__init__(
            f"The user has not confirmed yet that this memory must be deleted: "
            f"{to_json(describe_memory(number, memory))}. Do not call delete_memory "
            "again now: say what the memory is in your reply and ask the user to "
            "confirm that it must be deleted"
        )


class ViewMemories(Tool):
    """Read everything that you remember about the user.

    Use it when they ask for ideas, a recommendation or advice, or do not know what to
    do, when they ask what you remember, and before saving, correcting or deleting a
    memory. Do not use it for anything else, such as their tasks or a normal chat.
    """

    name = "view_memories"
    changes_data = False

    def run(self, context: ToolContext) -> dict[str, Any]:
        context.just_shown |= context.remembered.ids
        return {"memories": context.remembered.describe()}


class SaveMemory(Tool):
    """Remember something lasting about the user, or correct what you remember.

    Use it on your own when the user tells a taste, a concern or something that they
    would like to do some day, also in passing. Do not use it for what is true only for
    a moment, for what you deduce, for tasks, or for what you already remember. If
    something delicate needs permission, it returns an error and you must ask.
    """

    name = "save_memory"
    changes_data = True

    kind: MemoryKind = Field(
        description="taste (what they like or not), concern (what worries them), wish "
        "(what they want to do some day) or about (any other fact about them)"
    )
    content: str = Field(
        description="One short fact about the user, in the language in which they say "
        "it. Up to 200 characters together with the reason"
    )
    reason: str | None = Field(
        description="Why, in the words of the user. Null if they did not say it: do "
        "not invent it. When you correct a memory, repeat its reason if it is still "
        "true, because the new version replaces everything"
    )
    delicate: bool = Field(
        description="True if it is about health, such as an allergy, about money, or "
        "a fact about another person. What the user likes, feels or wants to do is "
        "about the user, even if they mention someone"
    )
    replaces: int | None = Field(
        description="Number of the memory that this one corrects or completes. Null "
        "if it is new"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        _require_seen(context)
        if self.replaces is not None:
            context.remembered.find(self.replaces)
        if self.delicate and not context.may_remember_delicate:
            context.asks_to_remember = True
            raise PermissionToRememberError
        if self.replaces is None:
            memory = context.memories.add(self.kind, self.content, self.reason)
            number = context.remembered.add(memory)
            context.seen.add(memory.id)
            return {
                "saved": describe_memory(number, memory),
                "next": "Say in your reply what you have noted",
            }
        previous = context.remembered.find(self.replaces)
        corrected = context.memories.correct(
            previous.id,
            {"kind": self.kind, "content": self.content, "reason": self.reason},
        )
        context.remembered.update(self.replaces, corrected)
        return {
            "corrected": describe_memory(self.replaces, corrected),
            "before": describe_memory(self.replaces, previous),
            "next": "Say in your reply what has changed in what you remember",
        }


class DeleteMemory(Tool):
    """Delete a memory for ever.

    Use it only when the user asks you to forget it, or to join it with another one.
    The first call deletes nothing: it returns an error, and you must ask the user to
    confirm. Call it again only if the next message of the user confirms it. If several
    memories match, ask which one.
    """

    name = "delete_memory"
    changes_data = True

    number: int = Field(description="Number of the memory in what you remember")

    def run(self, context: ToolContext) -> dict[str, Any]:
        # The instructions of this message already show the ones that wait.
        if context.remembered.id_of(self.number) not in context.confirmable:
            _require_seen(context)
        memory = context.remembered.find(self.number)
        if memory.id not in context.confirmable:
            if memory.id not in context.deletion_requests:
                context.deletion_requests.append(memory.id)
            raise ForgettingNotConfirmedError(self.number, memory)
        context.memories.delete(memory.id)
        context.remembered.update(self.number, None)
        return {
            "deleted": describe_memory(self.number, memory),
            "next": "Say that you no longer remember it, but that what was said is "
            "still written in the chat",
        }


def _require_seen(context: ToolContext) -> None:
    ids = context.remembered.ids
    if not ids <= context.seen:
        context.just_shown |= ids
        raise UnseenMemoriesError(context.remembered.describe())
