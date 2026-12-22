"""Test the tools as the model uses them: with text arguments and results."""

import datetime as dt
import json
from typing import Any

import pytest

from adapters.outbound.memory_tasks import MemoryTasks
from application.model import ToolCall, ToolResult
from application.task_tools import TaskTools
from application.tasks import Tasks

NOW = dt.datetime(2030, 1, 15, 18, 0, tzinfo=dt.UTC)
DENTIST = {
    "title": "Dentista",
    "date": "2030-01-16",
    "time": "10:00",
    "duration_minutes": None,
    "whole_week": False,
}
STRICT_KEYWORDS = {
    "additionalProperties",
    "anyOf",
    "description",
    "format",
    "pattern",
    "properties",
    "required",
    "title",
    "type",
}


@pytest.fixture
def tools() -> TaskTools:
    return TaskTools(Tasks(MemoryTasks(), now=lambda: NOW))


def run(tools: TaskTools, name: str, arguments: object) -> ToolResult:
    return tools.start().run(ToolCall("call_1", name, arguments))


def agenda(tools: TaskTools) -> list[dict[str, Any]]:
    result = run(tools, "view_agenda", {"start": "2030-01-15", "end": "2030-01-31"})
    assert not result.is_error
    assert not result.data_changed
    found: list[dict[str, Any]] = json.loads(result.content)["tasks"]
    return found


def test_create_task_returns_the_saved_task(tools: TaskTools) -> None:
    result = run(tools, "create_task", DENTIST)

    task = json.loads(result.content)
    assert (result.call_id, result.is_error, result.data_changed) == (
        "call_1",
        False,
        True,
    )
    assert task == {
        "id": task["id"],
        "title": "Dentista",
        "date": "2030-01-16",
        "weekday": "Wednesday",
        "any_day_from": None,
        "any_day_until": None,
        "time": "10:00",
        "duration_minutes": None,
        "status": "pending",
    }
    assert agenda(tools) == [task]


def test_task_is_found_moved_and_completed(tools: TaskTools) -> None:
    run(tools, "create_task", DENTIST)
    [task] = agenda(tools)

    moved = run(
        tools,
        "move_task",
        {
            "task_id": task["id"],
            "date": "2030-01-18",
            "time": None,
            "whole_week": False,
        },
    )
    done = run(tools, "complete_task", {"task_id": task["id"]})

    expected = task | {"date": "2030-01-18", "weekday": "Friday"}
    assert json.loads(moved.content) == expected
    assert json.loads(done.content) == expected | {"status": "done"}
    assert moved.data_changed
    assert done.data_changed


@pytest.mark.parametrize(
    ("name", "arguments", "reason"),
    [
        ("create_task", DENTIST | {"time": "25:00"}, "time: "),
        ("create_task", DENTIST | {"time": "10:00:00Z"}, "HH:MM"),
        ("create_task", DENTIST | {"date": "mañana"}, "date: "),
        ("create_task", DENTIST | {"date": None}, "The day is missing"),
        ("create_task", DENTIST | {"date": "2030-01-14"}, "today is 2030-01-15"),
        ("create_task", DENTIST | {"color": "red"}, "color: "),
        ("create_task", {"title": "Dentista"}, "date: "),
        ("create_task", "Dentista", "arguments: "),
        ("complete_task", {"task_id": "unknown"}, "no task with that id"),
        ("delete_task", {"task_id": "1"}, "does not exist"),
    ],
)
def test_error_explains_the_reason_and_changes_nothing(
    tools: TaskTools, name: str, arguments: object, reason: str
) -> None:
    result = run(tools, name, arguments)

    assert result.is_error
    assert not result.data_changed
    assert reason in result.content
    assert agenda(tools) == []


def test_every_tool_is_described(tools: TaskTools) -> None:
    assert [tool.name for tool in tools.definitions] == [
        "create_task",
        "view_agenda",
        "move_task",
        "complete_task",
    ]
    for tool in tools.definitions:
        assert tool.description
        for field in tool.input_schema["properties"].values():
            assert field["description"]


def test_schemas_follow_the_rules_of_strict_mode(tools: TaskTools) -> None:
    for tool in tools.definitions:
        schema = tool.input_schema
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])
        nodes = [schema, *schema["properties"].values()]
        nodes += [option for node in nodes for option in node.get("anyOf", [])]
        for node in nodes:
            assert set(node) <= STRICT_KEYWORDS


def test_task_without_a_day_is_for_this_week(tools: TaskTools) -> None:
    arguments = DENTIST | {"title": "Comprar leche", "date": None, "time": None}

    task = json.loads(run(tools, "create_task", arguments).content)

    assert (task["date"], task["weekday"], task["time"]) == (None, None, None)
    assert (task["any_day_from"], task["any_day_until"]) == ("2030-01-14", "2030-01-20")


@pytest.mark.parametrize(
    ("existing", "new"),
    [
        ({"date": None, "time": None}, {"date": "2030-01-16"}),
        ({"date": "2030-01-16"}, {"date": None, "time": None}),
    ],
)
def test_day_and_week_are_compared_with_each_other(
    tools: TaskTools, existing: dict[str, Any], new: dict[str, Any]
) -> None:
    run(tools, "create_task", DENTIST | existing)

    result = run(tools, "create_task", DENTIST | {"title": "Cita"} | new)

    assert result.is_error
    assert "Dentista" in result.content
    assert len(agenda(tools)) == 1


def test_other_weeks_are_not_compared(tools: TaskTools) -> None:
    run(tools, "create_task", DENTIST | {"date": None, "time": None})

    result = run(tools, "create_task", DENTIST | {"date": "2030-01-21"})

    assert not result.is_error
