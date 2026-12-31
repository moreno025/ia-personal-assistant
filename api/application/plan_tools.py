"""Tools that let the model propose the plan of a day and save it."""

import datetime as dt
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from application.day_plan import Placement
from application.tool_base import (
    WEEKDAYS,
    HourAndMinute,
    TaskTool,
    ToolContext,
    describe_task,
)
from domain.day_plan import DayPlan


class PlanNotConfirmedError(Exception):
    """There is no plan that the user can have confirmed with this message."""


def describe_plan(plan: DayPlan) -> dict[str, Any]:
    """Write what the model needs to know about a plan."""
    return {
        "date": plan.date.isoformat(),
        "weekday": WEEKDAYS[plan.date.weekday()],
        "start": f"{plan.start:%H:%M}",
        "end": f"{plan.end:%H:%M}",
        "schedule": [
            {
                "task_id": entry.task_id,
                "title": entry.title,
                "time": f"{entry.time:%H:%M}",
                "duration_minutes": entry.duration_minutes,
                "already_had_this_time": entry.fixed,
                "duration_is_proposed": entry.duration_proposed,
            }
            for entry in plan.entries
        ],
    }


class PlannedTask(BaseModel):
    """A task without a time and the one that it would have."""

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(description="Id returned by another tool")
    time: HourAndMinute = Field(description="Start time as HH:MM, 24 hours")
    duration_minutes: int | None = Field(
        description="From 1 to 1440. Propose a realistic one if the task has none. "
        "Null if the task has one, because it cannot be changed here"
    )


class PlanDay(TaskTool):
    """Propose a schedule for a day, without saving it.

    Use it only when the user asks to organize or plan a day, or to change the plan
    that you have just proposed. Call view_agenda for that day first. Give a time to
    the pending tasks without one, of that day or for any day of its week. The tasks
    with a time stay where they are: do not include them, and place the others around
    them. One without duration takes one hour. Tasks cannot overlap, but one can start
    when another ends. If not everything fits, leave out what matters least.

    The user sees the plan as a card below your reply.
    """

    name = "plan_day"
    changes_data = False

    date: dt.date = Field(description="Day to organize")
    start: HourAndMinute | None = Field(
        description="From what time, as HH:MM. Null if the user did not say it: 09:00"
    )
    end: HourAndMinute | None = Field(
        description="Until what time, as HH:MM. Null if the user did not say it: 21:00"
    )
    tasks: list[PlannedTask] = Field(description="Tasks that receive a time")

    def run(self, context: ToolContext) -> dict[str, Any]:
        context.planning = True
        proposal = context.planner.propose(
            self.date,
            [
                Placement(task.task_id, task.time, task.duration_minutes)
                for task in self.tasks
            ],
            self.start,
            self.end,
        )
        context.proposed_plan = proposal.plan
        return {
            "proposed_but_not_saved": describe_plan(proposal.plan),
            "left_out": [describe_task(task) for task in proposal.left_out],
            "next": "The user sees this plan as a card: do not repeat its times. Name "
            "the tasks left out, if any, and ask whether to save the plan",
        }


class SavePlan(TaskTool):
    """Save the plan that your previous reply proposed, exactly as it was shown.

    Use it only if the new message of the user confirms that plan.
    """

    name = "save_plan"
    changes_data = True

    def run(self, context: ToolContext) -> dict[str, Any]:
        if context.planning:
            raise PlanNotConfirmedError(
                "The user has not seen the new plan yet. Do not call save_plan again "
                "now: ask the user to confirm the new plan in the next message"
            )
        if context.pending_plan is None:
            raise PlanNotConfirmedError(
                "Your previous reply did not propose any plan, so there is nothing to "
                "confirm. Offer to propose it again"
            )
        saved = context.planner.save(context.pending_plan)
        return {"saved": [describe_task(task) for task in saved]}
