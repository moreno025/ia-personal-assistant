"""Outbound adapter: tasks stored in Supabase."""

import datetime as dt
from collections.abc import Sequence
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import BaseModel

from adapters.outbound.supabase_client import storage_errors
from domain.task import Task, TaskStatus

COLUMNS = "id,title,date,time,duration_minutes,whole_week,status,times_postponed"


class TaskRow(BaseModel):
    """A row of the table, with the names of its columns."""

    id: UUID
    title: str
    date: dt.date
    time: dt.time | None
    duration_minutes: int | None
    whole_week: bool
    status: TaskStatus
    times_postponed: int

    def to_task(self) -> Task:
        """Build the task of the domain."""
        return Task(
            id=str(self.id),
            title=self.title,
            date=self.date,
            time=self.time,
            duration_minutes=self.duration_minutes,
            whole_week=self.whole_week,
            status=self.status,
            times_postponed=self.times_postponed,
        )


class SupabaseTasks:
    """Implement the TaskRepository port for the tasks of one user."""

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def save(self, task: Task) -> None:
        """Add the task, or replace the one with the same id."""
        self.save_all([task])

    def save_all(self, tasks: Sequence[Task]) -> None:
        """Save several tasks in one request, which is one transaction."""
        rows = [
            TaskRow.model_validate(task, from_attributes=True).model_dump(mode="json")
            | {"user_id": self._user_id}
            for task in tasks
        ]
        with storage_errors():
            self._client.table("tasks").upsert(rows).execute()

    def get(self, task_id: str) -> Task | None:
        """Return the task, or None if it does not exist."""
        uuid = _parse_uuid(task_id)
        if uuid is None:
            return None
        with storage_errors():
            response = (
                self._client.table("tasks")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .eq("id", uuid)
                .execute()
            )
        rows = _to_tasks(response.data)
        return rows[0] if rows else None

    def between(self, start: dt.date, end: dt.date) -> list[Task]:
        """Return the tasks that share a day with the range, in any order."""
        monday = start - dt.timedelta(days=start.weekday())
        with storage_errors():
            response = (
                self._client.table("tasks")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .lte("date", end.isoformat())
                .or_(f"date.gte.{start},and(whole_week.is.true,date.gte.{monday})")
                .execute()
            )
        return _to_tasks(response.data)

    def pending_before(self, day: dt.date) -> list[Task]:
        """Return the pending tasks whose last day is before that one, in any order."""
        monday = day - dt.timedelta(days=day.weekday())
        with storage_errors():
            response = (
                self._client.table("tasks")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .eq("status", TaskStatus.PENDING.value)
                .lt("date", day.isoformat())
                .or_(f"whole_week.is.false,date.lt.{monday}")
                .execute()
            )
        return _to_tasks(response.data)

    def delete(self, task_id: str) -> None:
        """Delete the task, if it exists."""
        uuid = _parse_uuid(task_id)
        if uuid is None:
            return
        with storage_errors():
            self._client.table("tasks").delete().eq("user_id", self._user_id).eq(
                "id", uuid
            ).execute()


def _to_tasks(rows: object) -> list[Task]:
    assert isinstance(rows, list)
    return [TaskRow.model_validate(row).to_task() for row in rows]


def _parse_uuid(value: str) -> str | None:
    # The model can invent an id, and Postgres would reject the whole request.
    try:
        return str(UUID(value))
    except ValueError:
        return None
