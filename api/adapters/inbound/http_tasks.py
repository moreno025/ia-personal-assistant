"""HTTP adapter: the endpoints that read and change the tasks."""

import datetime as dt
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TypedDict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, with_config

from application.storage import StorageUnavailableError
from application.tasks import TaskNotFoundError, Tasks
from application.tool_base import HourAndMinute
from domain.task import InvalidTaskError, Task, TaskStatus


class NewTask(BaseModel):
    """Body of POST /tasks."""

    model_config = ConfigDict(extra="forbid")

    title: str
    date: dt.date
    whole_week: bool = False
    time: HourAndMinute | None = None
    duration_minutes: int | None = None


class StatusChange(BaseModel):
    """Body of PATCH /tasks/{id} that changes the status."""

    model_config = ConfigDict(extra="forbid")

    status: TaskStatus


@with_config(extra="forbid")
class ContentChange(TypedDict, total=False):
    """Body of PATCH /tasks/{id} that changes the content.

    What is not sent stays the same, and null removes the time or the duration.
    """

    title: str
    date: dt.date
    whole_week: bool
    time: HourAndMinute | None
    duration_minutes: int | None


class TaskResponse(BaseModel):
    """A task, as the user sees it. The date of a week is its Monday."""

    id: str
    title: str
    date: dt.date
    whole_week: bool
    time: str | None
    duration_minutes: int | None
    status: TaskStatus


class AgendaResponse(BaseModel):
    """The tasks of some days and the overdue ones, with the date of the user."""

    today: dt.date
    tasks: list[TaskResponse]
    overdue: list[TaskResponse]


def create_tasks_router(tasks: Tasks) -> APIRouter:
    """Create the endpoints of the tasks, which do not check the session."""
    router = APIRouter()

    @router.get("/agenda")
    def read_agenda(
        start: dt.date | None = None, end: dt.date | None = None
    ) -> AgendaResponse:
        """Return the tasks between two days, both included. By default, today."""
        with _http_errors():
            overview = tasks.overview(start, end)
        return AgendaResponse(
            today=overview.today,
            tasks=[_to_response(task) for task in overview.tasks],
            overdue=[_to_response(task) for task in overview.overdue],
        )

    @router.post("/tasks", status_code=201)
    def create_task(new: NewTask) -> TaskResponse:
        with _http_errors():
            return _to_response(
                tasks.create(
                    new.title, new.date, new.time, new.duration_minutes, new.whole_week
                )
            )

    @router.patch("/tasks/{task_id}")
    def change_task(task_id: str, change: StatusChange | ContentChange) -> TaskResponse:
        """Change either the status or the content of a task."""
        with _http_errors():
            if not isinstance(change, StatusChange):
                return _to_response(tasks.edit(task_id, change))
            match change.status:
                case TaskStatus.DONE:
                    return _to_response(tasks.complete(task_id))
                case TaskStatus.SKIPPED:
                    return _to_response(tasks.skip(task_id))
                case TaskStatus.PENDING:
                    return _to_response(tasks.reopen(task_id))

    @router.delete("/tasks/{task_id}", status_code=204)
    def delete_task(task_id: str) -> None:
        with _http_errors():
            tasks.delete(task_id)

    return router


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except InvalidTaskError as error:
        raise HTTPException(422, {"code": error.reason.value}) from error
    except TaskNotFoundError as error:
        raise HTTPException(404, "The task does not exist") from error
    except StorageUnavailableError as error:
        raise HTTPException(503, "The tasks are not available") from error


def _to_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        title=task.title,
        date=task.date,
        whole_week=task.whole_week,
        time=task.time.strftime("%H:%M") if task.time else None,
        duration_minutes=task.duration_minutes,
        status=task.status,
    )
