"""What the tools of the assistant share.

The model reads the docstring of each tool and the description of its fields.
"""

import datetime as dt
import json
import re
from abc import abstractmethod
from dataclasses import dataclass, field
from typing import Annotated, Any, ClassVar

from pydantic import BaseModel, BeforeValidator, ConfigDict, WithJsonSchema

from application.day_plan import DayPlanner
from application.memories import Memories
from application.memory_text import NumberedMemories
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.tasks import Tasks
from domain.day_plan import DayPlan
from domain.task import Task

TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"
WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def _parse_time(value: object) -> dt.time:
    if not isinstance(value, str) or not re.fullmatch(TIME_PATTERN, value):
        raise ValueError("must be HH:MM, from 00:00 to 23:59")
    return dt.time.fromisoformat(value)


HourAndMinute = Annotated[
    dt.time,
    BeforeValidator(_parse_time),
    WithJsonSchema({"type": "string", "pattern": TIME_PATTERN}),
]


def describe_task(task: Task) -> dict[str, Any]:
    """Write what the model needs to know about a task."""
    day = None if task.whole_week else task.date
    return {
        "id": task.id,
        "title": task.title,
        "date": day.isoformat() if day else None,
        "weekday": WEEKDAYS[day.weekday()] if day else None,
        "any_day_from": None if day else task.date.isoformat(),
        "any_day_until": None if day else task.last_day.isoformat(),
        "time": task.time.strftime("%H:%M") if task.time else None,
        "duration_minutes": task.duration_minutes,
        "status": task.status.value,
    }


def to_json(content: object) -> str:
    """Write something for the model."""
    return json.dumps(content, ensure_ascii=False)


@dataclass
class ToolContext:
    """What the tools can use while one message is answered.

    `confirmable` has the tasks and memories that the previous reply asked to delete,
    and `deletion_requests` the ones that wait for the next message. In the same way,
    `pending_plan` is the one that the previous reply proposed and `proposed_plan` the
    one that waits for the next message. `planning` tells whether the model has tried
    to propose another one. `may_remember_delicate` tells whether
    the previous reply asked for permission, and `asks_to_remember` whether this one
    must do it.
    """

    tasks: Tasks
    planner: DayPlanner
    preferences: Preferences
    reasons: ReviewReasons
    memories: Memories
    remembered: NumberedMemories
    pending_plan: DayPlan | None = None
    proposed_plan: DayPlan | None = None
    planning: bool = False
    may_remember_delicate: bool = False
    asks_to_remember: bool = False
    confirmable: frozenset[str] = frozenset()
    deletion_requests: list[str] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)
    just_shown: set[str] = field(default_factory=set)


class Tool(BaseModel):
    """Base of the tools: the fields are the arguments that the model sends."""

    model_config = ConfigDict(extra="forbid")

    name: ClassVar[str]
    changes_data: ClassVar[bool]

    @abstractmethod
    def run(self, context: ToolContext) -> dict[str, Any]:
        """Do the work and return what the model needs to know."""
