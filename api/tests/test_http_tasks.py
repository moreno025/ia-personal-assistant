"""Test the endpoints of the tasks without starting a server."""

import datetime as dt
from collections.abc import Callable, Sequence
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from adapters.inbound.http import create_app
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_phrases import MemoryPhrases
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_subscriptions import MemorySubscriptions
from adapters.outbound.memory_tasks import MemoryTasks
from application.access import Access
from application.chat import Chat
from application.memories import Memories
from application.model import (
    ConversationItem,
    Instructions,
    ModelReply,
    ToolDefinition,
)
from application.notifications import Delivery, Notification, Notifications
from application.phrases import Phrases
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.storage import StorageUnavailableError
from application.tasks import Tasks
from application.tools import AssistantTools
from domain.device import Device
from domain.task import Task, TaskStatus

USER = UUID("00000000-0000-4000-8000-00000000000a")
NOW = dt.datetime(2030, 1, 15, 18, 0, tzinfo=dt.UTC)
TODAY = NOW.date()
FRIDAY = dt.date(2030, 1, 18)
DENTIST = Task("dentist", "Dentista", TODAY, dt.time(10), 30)
MILK = Task("milk", "Comprar leche", TODAY, whole_week=True)
OVERDUE = Task("overdue", "Gimnasio", dt.date(2030, 1, 14))
DENTIST_JSON = {
    "id": "dentist",
    "title": "Dentista",
    "date": "2030-01-15",
    "whole_week": False,
    "time": "10:00",
    "duration_minutes": 30,
    "status": "pending",
}


class AnySession:
    """Every token belongs to the authorized user."""

    def user_of(self, token: str) -> UUID:
        return USER


class UnusedModel:
    """These endpoints must work without the model."""

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        raise AssertionError


class BrokenTasks(MemoryTasks):
    """Fail as if the database were not running."""

    def get(self, task_id: str) -> Task | None:
        raise StorageUnavailableError("private cause")

    def between(self, start: dt.date, end: dt.date) -> list[Task]:
        raise StorageUnavailableError("private cause")


@pytest.fixture
def repository() -> MemoryTasks:
    repository = MemoryTasks()
    for task in (DENTIST, MILK, OVERDUE):
        repository.save(task)
    return repository


class UnusedNotifier:
    def send(self, device: Device, notification: Notification) -> Delivery:
        raise AssertionError("No notification is expected")


def create_client(repository: MemoryTasks) -> TestClient:
    tasks = Tasks(repository, lambda: NOW)
    preferences = Preferences(MemorySettings())
    memories = Memories(MemoryMemories(), lambda: NOW)
    tools = AssistantTools(
        tasks,
        preferences,
        ReviewReasons(MemoryReviews(), lambda: NOW),
        memories,
    )
    chat = Chat(UnusedModel(), tools, preferences, MemoryHistory(), lambda: NOW)
    app = create_app(
        docs_enabled=False,
        chat=chat,
        access=Access(AnySession(), USER),
        tasks=tasks,
        preferences=preferences,
        memories=memories,
        phrases=Phrases(MemoryPhrases(), lambda: NOW),
        notifications=Notifications(
            MemorySubscriptions(), UnusedNotifier(), MemoryHistory(), lambda: NOW
        ),
        push_public_key="public-key",
    )
    return TestClient(app, headers={"Authorization": "Bearer mine"})


@pytest.fixture
def client(repository: MemoryTasks) -> TestClient:
    return create_client(repository)


def ids(tasks: list[dict[str, Any]]) -> list[str]:
    return [task["id"] for task in tasks]


def test_agenda_without_dates_is_the_one_of_today(client: TestClient) -> None:
    response = client.get("/agenda")

    assert response.status_code == 200
    agenda = response.json()
    assert agenda["today"] == "2030-01-15"
    assert agenda["tasks"][0] == DENTIST_JSON
    assert ids(agenda["tasks"]) == ["dentist", "milk"]
    assert agenda["tasks"][1]["date"] == "2030-01-14"
    assert ids(agenda["overdue"]) == ["overdue"]


def test_agenda_of_another_day_has_its_tasks_and_those_of_its_week(
    client: TestClient, repository: MemoryTasks
) -> None:
    repository.save(Task("friday", "Cena", FRIDAY))

    agenda = client.get("/agenda?start=2030-01-18&end=2030-01-18").json()

    assert agenda["today"] == "2030-01-15"
    assert ids(agenda["tasks"]) == ["friday", "milk"]


@pytest.mark.parametrize(
    "dates",
    [
        "start=2030-01-18&end=2030-01-17",
        "start=2030-01-01&end=2030-02-01",
        "start=mañana",
    ],
)
def test_agenda_with_an_invalid_range_is_rejected(
    client: TestClient, dates: str
) -> None:
    assert client.get(f"/agenda?{dates}").status_code == 422


def test_created_task_is_returned_and_saved(
    client: TestClient, repository: MemoryTasks
) -> None:
    response = client.post("/tasks", json={"title": "Pan", "date": "2030-01-18"})

    assert response.status_code == 201
    created = response.json()
    assert created == {
        "id": created["id"],
        "title": "Pan",
        "date": "2030-01-18",
        "whole_week": False,
        "time": None,
        "duration_minutes": None,
        "status": "pending",
    }
    assert repository.get(created["id"]) == Task(created["id"], "Pan", FRIDAY)


def test_task_is_created_with_every_value(client: TestClient) -> None:
    complete = {
        "title": "Reunión",
        "date": "2030-01-18",
        "whole_week": False,
        "time": "09:05",
        "duration_minutes": 45,
    }
    week = {"title": "Reunión", "date": "2030-01-18", "whole_week": True}

    assert client.post("/tasks", json=complete).json().items() >= complete.items()
    assert client.post("/tasks", json=week).json()["date"] == "2030-01-14"


@pytest.mark.parametrize(
    ("task", "code"),
    [
        ({"title": " "}, "invalid_title"),
        ({"duration_minutes": 0}, "invalid_duration"),
        ({"date": "2030-01-14"}, "past_date"),
        ({"whole_week": True, "time": "10:00"}, "missing_day"),
        ({"title": "dentista", "time": "10:00"}, "duplicate"),
    ],
)
def test_rejected_task_has_the_code_of_its_reason(
    client: TestClient, repository: MemoryTasks, task: dict[str, Any], code: str
) -> None:
    response = client.post("/tasks", json={"title": "Pan", "date": "2030-01-15"} | task)

    assert response.status_code == 422
    assert response.json() == {"detail": {"code": code}}
    assert len(repository.between(TODAY, TODAY)) == 2


@pytest.mark.parametrize(
    "body",
    [
        {"date": "2030-01-15"},
        {"title": "Pan"},
        {"title": "Pan", "date": "2030-01-15", "time": "25:00"},
        {"title": "Pan", "date": "2030-01-15", "status": "done"},
    ],
)
def test_task_with_a_wrong_shape_is_rejected(
    client: TestClient, body: dict[str, Any]
) -> None:
    assert client.post("/tasks", json=body).status_code == 422


def test_status_changes_and_goes_back(client: TestClient) -> None:
    for status in ("done", "pending", "skipped", "pending"):
        response = client.patch("/tasks/dentist", json={"status": status})

        assert response.status_code == 200
        assert response.json() == DENTIST_JSON | {"status": status}


def test_only_the_content_that_is_sent_changes(client: TestClient) -> None:
    moved = client.patch("/tasks/dentist", json={"time": "12:00"})
    assert moved.json() == DENTIST_JSON | {"time": "12:00"}

    removed = client.patch(
        "/tasks/dentist", json={"time": None, "duration_minutes": None}
    )
    assert removed.json() == DENTIST_JSON | {"time": None, "duration_minutes": None}


@pytest.mark.parametrize(
    "body",
    [
        {"status": "done", "title": "Otra"},
        {"status": "other"},
        {"status": None},
        {"title": None},
        {"date": None},
        {"times_postponed": 3},
    ],
)
def test_change_with_a_wrong_shape_changes_nothing(
    client: TestClient, repository: MemoryTasks, body: dict[str, Any]
) -> None:
    assert client.patch("/tasks/dentist", json=body).status_code == 422
    assert repository.get("dentist") == DENTIST


def test_rejected_change_has_the_code_of_its_reason(
    client: TestClient, repository: MemoryTasks
) -> None:
    def code_of(body: dict[str, Any]) -> str:
        response = client.patch("/tasks/dentist", json=body)
        assert response.status_code == 422
        code: str = response.json()["detail"]["code"]
        return code

    assert code_of({}) == "no_changes"
    assert code_of({"date": "2030-01-14"}) == "past_date"
    client.patch("/tasks/dentist", json={"status": "done"})
    assert code_of({"title": "Otra"}) == "not_pending"
    assert code_of({"status": "skipped"}) == "not_pending"
    found = repository.get("dentist")
    assert found and found.status is TaskStatus.DONE


def test_deleted_task_no_longer_exists(
    client: TestClient, repository: MemoryTasks
) -> None:
    response = client.delete("/tasks/dentist")

    assert (response.status_code, response.content) == (204, b"")
    assert repository.get("dentist") is None
    assert client.delete("/tasks/dentist").status_code == 404


@pytest.mark.parametrize("body", [{"status": "done"}, {"title": "Otra"}])
def test_unknown_task_is_not_found(client: TestClient, body: dict[str, Any]) -> None:
    response = client.patch("/tasks/unknown", json=body)

    assert response.status_code == 404
    assert response.json() == {"detail": "The task does not exist"}


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/agenda", None),
        ("POST", "/tasks", {"title": "Pan", "date": "2030-01-15"}),
        ("PATCH", "/tasks/dentist", {"status": "done"}),
        ("DELETE", "/tasks/dentist", None),
    ],
)
def test_tasks_are_unavailable_without_the_database(
    method: str, path: str, body: dict[str, Any] | None
) -> None:
    response = create_client(BrokenTasks()).request(method, path, json=body)

    assert response.status_code == 503
    assert response.json() == {"detail": "The tasks are not available"}
