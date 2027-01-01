"""Tool that lets the model complete the last nightly review."""

from typing import Any

from pydantic import Field

from application.conversation import describe_day
from application.tool_base import Tool, ToolContext


class SaveReviewReasons(Tool):
    """Add to the last nightly review why something was not done.

    Use it only when the user tells the reason, such as "I was ill" or "I left work
    late", with one call for the whole message. If they do not tell it, do not use it,
    ask for it or invent it. It does not change any task.
    """

    name = "save_review_reasons"
    changes_data = True

    reason: str = Field(
        description="The reason in the words of the user, up to 500 characters, "
        "without what to do with the tasks"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        review = context.reasons.add(self.reason)
        return {"saved": True, "review_of": describe_day(review.date)}
