"""Use case: answer a message with an AI model that can use tools."""

import datetime as dt
import logging
from collections.abc import Callable

from application.model import (
    ChatModel,
    ConversationItem,
    ModelReply,
    ReplyError,
    ToolCall,
    ToolResult,
    ToolResults,
    UserMessage,
)
from application.task_tools import TOOLS, WEEKDAYS, TaskTools, ToolSession

logger = logging.getLogger(__name__)

MAX_TOOL_CALLS = 10
MAX_MODEL_REQUESTS = 6
UPCOMING_DAYS = 14

INSTRUCTIONS = """\
You are the personal assistant of a single user.

Replies:
- Reply in Spanish, unless the user asks for another language.
- Be brief and direct. Use only the length that the question needs.
- Be honest: if you do not know something, or a plan is not realistic, say so \
tactfully.

Tasks:
- Create, move or complete tasks only when the user asks for it or dictates it. \
If a change is your own idea, propose it and do not make it.
- Never guess a day or a time that the user does not say.
- Without a day, save the task for this week and say that it is for any day of \
this week, so that the user can choose one.
- An appointment or a meeting has a fixed time. If the user does not say it, save \
the task without time and ask at what time it is. Do not ask for the time of what \
can be done at any moment, such as shopping or an errand.
- Do not duplicate tasks. The user can repeat the same thing in other words, to \
insist or to correct it: then change the existing task or say that it already \
existed.
- If several tasks match what the user says, change none and ask which one.
- Claim that something is done only if the result of the tool confirms it. If a \
tool fails, say so.
- When you save or move a task, mention its day of the week, date and time.
- You cannot delete tasks yet. If the user asks for it, say so.
- You do not remember previous messages. When you ask something, give an example \
of a complete answer. If the task is already saved, the example names it, such as \
"The dentist tomorrow is at 10". If not, say that nothing was saved.
"""


class IncompleteReplyError(ReplyError):
    """The model answered, but not with a finished reply."""


class Chat:
    """Answer the messages of the user, each one on its own."""

    def __init__(
        self, model: ChatModel, tools: TaskTools, now: Callable[[], dt.datetime]
    ) -> None:
        """Receive the model, its tools and a clock in the time zone of the user."""
        self._model = model
        self._tools = tools
        self._now = now

    def reply(self, message: str) -> str:
        """Return the finished reply, or raise a ReplyError."""
        instructions = f"{INSTRUCTIONS}\n{describe_dates(self._now())}"
        conversation: list[ConversationItem] = [UserMessage(message)]
        session = self._tools.start()
        calls_left = MAX_TOOL_CALLS
        changes_saved = False
        try:
            for request in range(1, MAX_MODEL_REQUESTS + 1):
                reply = self._ask(instructions, conversation)
                if reply.outcome == "finished" and reply.text.strip():
                    return reply.text
                if reply.outcome != "tools" or request == MAX_MODEL_REQUESTS:
                    break
                results = [
                    _run(session, call) if position < calls_left else _over_limit(call)
                    for position, call in enumerate(reply.tool_calls)
                ]
                calls_left -= len(results)
                changes_saved |= any(result.data_changed for result in results)
                conversation += [reply, ToolResults(tuple(results))]
                session.results_sent()
            raise IncompleteReplyError
        except ReplyError as error:
            error.changes_saved = changes_saved
            raise

    def _ask(
        self, instructions: str, conversation: list[ConversationItem]
    ) -> ModelReply:
        reply = self._model.generate(
            instructions, self._tools.definitions, conversation
        )
        logger.info(
            "Model reply: outcome=%s input_tokens=%d output_tokens=%d",
            reply.outcome,
            reply.input_tokens,
            reply.output_tokens,
        )
        return reply


def _run(session: ToolSession, call: ToolCall) -> ToolResult:
    result = session.run(call)
    # The model could invent a name that contains private data.
    name = call.name if call.name in TOOLS else "unknown"
    logger.info("Tool call: name=%s ok=%s", name, not result.is_error)
    return result


def describe_dates(now: dt.datetime) -> str:
    """Write the current date and the next days, so that the model looks them up."""
    upcoming = "\n".join(
        f"- {_describe_day(now.date() + dt.timedelta(days=days))}"
        for days in range(1, UPCOMING_DAYS + 1)
    )
    return (
        f"Now it is {_describe_day(now.date())}, {now:%H:%M} ({now.tzinfo}).\n"
        f"Next days, starting tomorrow:\n{upcoming}\n"
    )


def _describe_day(day: dt.date) -> str:
    return f"{WEEKDAYS[day.weekday()]} {day.isoformat()}"


def _over_limit(call: ToolCall) -> ToolResult:
    return ToolResult(
        call.id,
        f"Nothing was changed. The limit of {MAX_TOOL_CALLS} tool calls per message "
        "was reached: tell the user what is left to do",
        is_error=True,
    )
