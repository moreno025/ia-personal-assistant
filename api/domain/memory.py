"""What the assistant remembers of the user and the rules it always follows."""

from dataclasses import dataclass
from enum import StrEnum

MAX_MEMORIES = 50
MAX_MEMORY_LENGTH = 200


class MemoryKind(StrEnum):
    """What a memory is about. `ABOUT` is any other fact about the user."""

    TASTE = "taste"
    CONCERN = "concern"
    WISH = "wish"
    ABOUT = "about"


class InvalidMemoryReason(StrEnum):
    """Rule of the memories that is not met."""

    BLANK = "blank"
    TOO_LONG = "too_long"
    REPEATED = "repeated"
    FULL = "full"


class InvalidMemoryError(Exception):
    """A rule of the memories is not met. The message explains it to the model."""

    def __init__(self, reason: InvalidMemoryReason, message: str) -> None:
        super().__init__(message)
        self.reason = reason


@dataclass(frozen=True)
class Memory:
    """Something lasting about the user, with the reason if they gave it.

    Both texts are kept in one line, without repeated spaces.
    """

    id: str
    kind: MemoryKind
    content: str
    reason: str | None = None

    def __post_init__(self) -> None:
        # A frozen dataclass does not allow self.content = ...
        object.__setattr__(self, "content", _in_one_line(self.content))
        object.__setattr__(self, "reason", _in_one_line(self.reason or "") or None)
        if not self.content:
            raise InvalidMemoryError(
                InvalidMemoryReason.BLANK, "The text of the memory is missing"
            )
        if len(self.content) + len(self.reason or "") > MAX_MEMORY_LENGTH:
            raise InvalidMemoryError(
                InvalidMemoryReason.TOO_LONG,
                f"The text and the reason together must not have more than "
                f"{MAX_MEMORY_LENGTH} characters",
            )

    def says_the_same_as(self, other: "Memory") -> bool:
        """Tell whether both have the same text, ignoring capital letters."""
        return self.content.casefold() == other.content.casefold()


def _in_one_line(text: str) -> str:
    return " ".join(text.split())
