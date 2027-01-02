"""Test the tools as the model uses them: with text arguments and results."""

import datetime as dt
import json
from typing import Any

import pytest

from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.memories import Memories
from application.model import ToolCall, ToolResult
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.tasks import Tasks
from application.tools import AssistantTools
from domain.task import Task

NOW = dt.datetime(2030, 1, 15, 18, 0, tzinfo=dt.UTC)
DENTIST = {
    "title": "Dentista",
    "date": "2030-01-16",
    "time": "10:00",
    "duration_minutes": None,
    "whole_week": False,
}
STRICT_KEYWORDS = {
    "$defs",
    "$ref",
    "items",
    "additionalProperties",
    "anyOf",
    "description",
    "enum",
    "format",
    "pattern",
    "properties",
    "required",
    "title",
    "type",
}


def create_tools(tasks: Tasks) -> AssistantTools:
    return AssistantTools(
        tasks,
        Preferences(MemorySettings()),
        ReviewReasons(MemoryReviews(), lambda: NOW),
        Memories(MemoryMemories(), lambda: NOW),
    )


@pytest.fixture
def tools() -> AssistantTools:
    return create_tools(Tasks(MemoryTasks(), now=lambda: NOW))


def run(tools: AssistantTools, name: str, arguments: object) -> ToolResult:
    return tools.start().run(ToolCall("call_1", name, arguments))


def agenda(tools: AssistantTools) -> list[dict[str, Any]]:
    result = run(tools, "view_agenda", {"start": "2030-01-15", "end": "2030-01-31"})
    assert not result.is_error
    assert not result.data_changed
    found: list[dict[str, Any]] = json.loads(result.content)["tasks"]
    return found


def test_create_task_returns_the_saved_task(tools: AssistantTools) -> None:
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


def test_task_is_found_moved_and_completed(tools: AssistantTools) -> None:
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
        ("delete_task", {"task_id": "unknown"}, "no task with that id"),
        ("skip_task", {"task_id": "unknown"}, "no task with that id"),
        ("view_overdue", {"start": "2030-01-01"}, "start: "),
        ("invented", {"task_id": "1"}, "does not exist"),
    ],
)
def test_error_explains_the_reason_and_changes_nothing(
    tools: AssistantTools, name: str, arguments: object, reason: str
) -> None:
    result = run(tools, name, arguments)

    assert result.is_error
    assert not result.data_changed
    assert reason in result.content
    assert agenda(tools) == []


def test_overdue_task_is_found_and_skipped() -> None:
    repository = MemoryTasks()
    repository.save(Task("t1", "Gimnasio", dt.date(2030, 1, 14)))
    repository.save(Task("t2", "Dentista", NOW.date()))
    tools = create_tools(Tasks(repository, now=lambda: NOW))

    overdue = run(tools, "view_overdue", {})
    [task] = json.loads(overdue.content)["tasks"]
    skipped = run(tools, "skip_task", {"task_id": "t1"})

    assert (task["id"], task["status"], overdue.data_changed) == (
        "t1",
        "pending",
        False,
    )
    assert json.loads(skipped.content) == task | {"status": "skipped"}
    assert skipped.data_changed
    assert json.loads(run(tools, "view_overdue", {}).content) == {"tasks": []}
    days = {"start": "2030-01-14", "end": "2030-01-14"}
    agenda_of_monday = json.loads(run(tools, "view_agenda", days).content)
    assert agenda_of_monday["tasks"] == [task | {"status": "skipped"}]


def test_done_task_is_not_skipped(tools: AssistantTools) -> None:
    run(tools, "create_task", DENTIST)
    [task] = agenda(tools)
    run(tools, "complete_task", {"task_id": task["id"]})

    result = run(tools, "skip_task", {"task_id": task["id"]})

    assert result.is_error
    assert not result.data_changed
    assert "already done" in result.content
    assert agenda(tools) == [task | {"status": "done"}]


def objects(schema: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the schema of the arguments and those of the objects inside them."""
    inside = schema.get("$defs", {}).values()
    return [schema, *(part for part in inside if part["type"] == "object")]


def test_every_tool_is_described(tools: AssistantTools) -> None:
    assert [tool.name for tool in tools.definitions] == [
        "create_task",
        "view_agenda",
        "view_overdue",
        "move_task",
        "complete_task",
        "skip_task",
        "delete_task",
        "plan_day",
        "save_plan",
        "change_settings",
        "save_review_reasons",
        "view_memories",
        "save_memory",
        "delete_memory",
    ]
    for tool in tools.definitions:
        assert tool.description
        for part in objects(tool.input_schema):
            for field in part["properties"].values():
                assert field["description"]


def test_schemas_follow_the_rules_of_strict_mode(tools: AssistantTools) -> None:
    for tool in tools.definitions:
        for schema in objects(tool.input_schema):
            assert schema["additionalProperties"] is False
            assert set(schema["required"]) == set(schema["properties"])
            nodes = [schema, *schema["properties"].values()]
            nodes += [option for node in nodes for option in node.get("anyOf", [])]
            nodes += [node["items"] for node in nodes if "items" in node]
            for node in nodes:
                assert set(node) <= STRICT_KEYWORDS


def test_task_without_a_day_is_for_this_week(tools: AssistantTools) -> None:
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
    tools: AssistantTools, existing: dict[str, Any], new: dict[str, Any]
) -> None:
    run(tools, "create_task", DENTIST | existing)

    result = run(tools, "create_task", DENTIST | {"title": "Cita"} | new)

    assert result.is_error
    assert "Dentista" in result.content
    assert len(agenda(tools)) == 1


def test_other_weeks_are_not_compared(tools: AssistantTools) -> None:
    run(tools, "create_task", DENTIST | {"date": None, "time": None})

    result = run(tools, "create_task", DENTIST | {"date": "2030-01-21"})

    assert not result.is_error


def delete(task: Task, call_id: str = "call_1") -> ToolCall:
    return ToolCall(call_id, "delete_task", {"task_id": task.id})


def test_first_deletion_only_asks_even_if_it_is_repeated() -> None:
    tasks = Tasks(MemoryTasks(), now=lambda: NOW)
    task = tasks.create("Dentista", None)
    session = create_tools(tasks).start()

    results = [session.run(delete(task))]
    session.results_sent()
    results.append(session.run(delete(task)))

    for result in results:
        assert result.is_error
        assert not result.data_changed
        assert "Nothing was changed" in result.content
        assert "Dentista" in result.content
    assert session.deletion_requests == (task.id,)
    assert tasks.find(task.id) == task


def test_confirmed_tasks_are_deleted_and_nothing_else() -> None:
    tasks = Tasks(MemoryTasks(), now=lambda: NOW)
    dentist, bread, milk = (
        tasks.create(title, None) for title in ("Dentista", "Pan", "Leche")
    )
    session = create_tools(tasks).start(confirmable=[dentist.id, bread.id])

    results = [session.run(delete(task)) for task in (dentist, bread, milk)]

    assert [result.is_error for result in results] == [False, False, True]
    assert [result.data_changed for result in results] == [True, True, False]
    assert json.loads(results[0].content)["deleted"]["title"] == "Dentista"
    assert tasks.agenda(NOW.date(), NOW.date()) == [milk]
    assert session.deletion_requests == (milk.id,)


def test_waiting_tasks_are_described_unless_they_no_longer_exist() -> None:
    tasks = Tasks(MemoryTasks(), now=lambda: NOW)
    task = tasks.create("Dentista", None)
    tools = create_tools(tasks)
    session = tools.start(confirmable=[task.id, "gone"])

    assert task.id in session.describe_confirmable()
    assert "gone" not in session.describe_confirmable()
    assert tools.start().describe_confirmable() == ""
    assert tools.start(confirmable=["gone"]).describe_confirmable() == ""

    tasks.delete(task.id)
    result = session.run(delete(task))
    assert result.is_error
    assert "no task with that id" in result.content


WEDNESDAY = dt.date(2030, 1, 16)
GYM = Task("gym", "Gimnasio", WEDNESDAY)
MILK = Task("milk", "Leche", WEDNESDAY, duration_minutes=15, whole_week=True)
SAVE = ToolCall("save", "save_plan", {})


def plan_at(*times: str, task: str = "gym") -> ToolCall:
    placed = [{"task_id": task, "time": time, "duration_minutes": 60} for time in times]
    arguments = {"date": "2030-01-16", "start": None, "end": None, "tasks": placed}
    return ToolCall("plan", "plan_day", arguments)


@pytest.fixture
def repository() -> MemoryTasks:
    repository = MemoryTasks()
    repository.save_all(
        [Task("dentist", "Dentista", WEDNESDAY, dt.time(10)), GYM, MILK]
    )
    return repository


@pytest.fixture
def planning_tools(repository: MemoryTasks) -> AssistantTools:
    return create_tools(Tasks(repository, now=lambda: NOW))


def test_plan_is_proposed_with_what_was_left_out_and_not_saved(
    planning_tools: AssistantTools, repository: MemoryTasks
) -> None:
    session = planning_tools.start()

    result = session.run(plan_at("18:00"))

    content = json.loads(result.content)
    assert (result.is_error, result.data_changed) == (False, False)
    assert content["proposed_but_not_saved"] == {
        "date": "2030-01-16",
        "weekday": "Wednesday",
        "start": "09:00",
        "end": "21:00",
        "schedule": [
            {
                "task_id": "dentist",
                "title": "Dentista",
                "time": "10:00",
                "duration_minutes": None,
                "already_had_this_time": True,
                "duration_is_proposed": False,
            },
            {
                "task_id": "gym",
                "title": "Gimnasio",
                "time": "18:00",
                "duration_minutes": 60,
                "already_had_this_time": False,
                "duration_is_proposed": True,
            },
        ],
    }
    assert [task["title"] for task in content["left_out"]] == ["Leche"]
    assert session.proposed_plan is not None
    assert repository.get("gym") == GYM


@pytest.mark.parametrize(
    ("call", "reason"),
    [
        (plan_at("10:30"), "overlaps"),
        (plan_at(), "no tasks"),
        (plan_at("25:00"), "tasks.0.time: "),
        (plan_at("12:00", task="unknown"), "no task with the id"),
    ],
)
def test_invalid_plan_is_not_proposed(
    planning_tools: AssistantTools, call: ToolCall, reason: str
) -> None:
    session = planning_tools.start()

    result = session.run(call)

    assert result.is_error
    assert reason in result.content
    assert session.proposed_plan is None


def test_last_valid_plan_is_the_proposed_one(planning_tools: AssistantTools) -> None:
    session = planning_tools.start()

    for time in ("10:30", "12:00", "18:00"):
        session.run(plan_at(time))

    assert session.proposed_plan is not None
    assert [entry.time.hour for entry in session.proposed_plan.proposed] == [18]


def test_only_the_plan_of_the_previous_reply_is_saved(
    planning_tools: AssistantTools, repository: MemoryTasks
) -> None:
    proposing = planning_tools.start()
    proposing.run(plan_at("18:00"))
    same_message = proposing.run(SAVE)
    without_plan = planning_tools.start().run(SAVE)

    assert (same_message.is_error, without_plan.is_error) == (True, True)
    assert "has not seen the new plan" in same_message.content
    assert "did not propose any plan" in without_plan.content
    assert repository.get("gym") == GYM

    confirming = planning_tools.start(pending_plan=proposing.proposed_plan)
    saved = confirming.run(SAVE)

    assert (saved.is_error, saved.data_changed) == (False, True)
    assert [task["time"] for task in json.loads(saved.content)["saved"]] == ["18:00"]
    assert repository.get("gym") == Task(
        "gym", "Gimnasio", WEDNESDAY, dt.time(18), duration_minutes=60
    )
    assert confirming.run(SAVE).is_error


@pytest.mark.parametrize("time", ["19:00", "10:30"])
def test_previous_plan_is_not_saved_after_trying_another_one(
    planning_tools: AssistantTools, repository: MemoryTasks, time: str
) -> None:
    first = planning_tools.start()
    first.run(plan_at("18:00"))
    second = planning_tools.start(pending_plan=first.proposed_plan)
    second.run(plan_at(time))

    assert second.run(SAVE).is_error
    assert repository.get("gym") == GYM


def test_pending_plan_is_described(planning_tools: AssistantTools) -> None:
    first = planning_tools.start()
    first.run(plan_at("18:00"))

    described = planning_tools.start(
        pending_plan=first.proposed_plan
    ).describe_confirmable()

    assert "not saved" in described
    assert "Gimnasio" in described
    assert "18:00" in described
