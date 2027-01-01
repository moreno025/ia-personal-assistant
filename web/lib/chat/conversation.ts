import type { StreamEvent } from "./events";
import type { Plan } from "./plan";

/** A message as the API stores it. */
export type StoredMessage = {
  role: "user" | "assistant";
  text: string;
  created_at: string;
  awaits_deletion: boolean;
  plan: Plan | null;
  /** Whether the assistant wrote it on its own, at night. */
  review: boolean;
};

export type Message = {
  role: "user" | "assistant";
  text: string;
  incomplete?: boolean;
  plan?: Plan;
  review?: boolean;
};

export type Failure = "unavailable" | "incomplete" | "lost";

/** The message being answered, or the last one if it has no answer. */
export type Turn =
  | { status: "idle" }
  | {
      status: "replying";
      message: string;
      text: string;
      changesSaved: boolean;
    }
  | {
      status: "failed";
      message: string;
      text: string;
      reason: Failure;
      changesSaved: boolean;
      retrying: boolean;
    }
  | { status: "expired" };

export type Conversation = {
  history: "loading" | "unavailable" | "ready";
  messages: Message[];
  /** Instant of the last stored message that the page knows. */
  lastStored: string | null;
  awaitsDeletion: boolean;
  /** Reply that has just arrived, for the screen reader. */
  announcement: string | null;
  turn: Turn;
  /** Null until the text kept in the browser has been read. */
  draft: string | null;
};

export type ConversationEvent =
  | StreamEvent
  | { type: "load" }
  | { type: "loaded"; messages: StoredMessage[] }
  | { type: "load-failed" }
  | { type: "refreshed"; messages: StoredMessage[] }
  | { type: "write"; draft: string }
  | { type: "send"; message: string }
  | { type: "failed"; reason: "unavailable" | "lost" }
  | { type: "retry" }
  | { type: "retry-failed" }
  | { type: "resend" }
  | { type: "answered"; messages: StoredMessage[] }
  | { type: "expired" };

export const EMPTY_CONVERSATION: Conversation = {
  history: "loading",
  messages: [],
  lastStored: null,
  awaitsDeletion: false,
  announcement: null,
  turn: { status: "idle" },
  draft: null,
};

export function reduceConversation(
  state: Conversation,
  event: ConversationEvent,
): Conversation {
  const { turn } = state;

  switch (event.type) {
    case "load":
      return { ...state, history: "loading" };
    case "loaded":
      return state.history === "ready" ? state : show(state, event.messages);
    case "load-failed":
      return state.history === "ready"
        ? state
        : { ...state, history: "unavailable" };
    case "refreshed":
      return turn.status === "idle" && hasNews(state, event.messages)
        ? {
            ...show(state, event.messages),
            announcement:
              state.history === "ready"
                ? (event.messages.at(-1)?.text ?? null)
                : state.announcement,
          }
        : state;
    case "write":
      return { ...state, draft: event.draft };
    case "send":
      return canSend(state)
        ? {
            ...state,
            messages: [...state.messages, ...unanswered(turn)],
            awaitsDeletion: false,
            announcement: null,
            turn: {
              status: "replying",
              message: event.message,
              text: "",
              changesSaved: false,
            },
          }
        : state;
    case "expired":
      return {
        ...state,
        turn: { status: "expired" },
        draft:
          "message" in turn
            ? [turn.message, state.draft].filter(Boolean).join("\n\n")
            : state.draft,
      };
    case "answered":
      return {
        ...show(state, event.messages),
        announcement: event.messages.at(-1)?.text ?? null,
      };
  }

  if (turn.status === "failed") {
    switch (event.type) {
      case "retry":
        return { ...state, turn: { ...turn, retrying: true } };
      case "retry-failed":
        return {
          ...state,
          turn: { ...turn, reason: "unavailable", retrying: false },
        };
      case "resend":
        return {
          ...state,
          turn: {
            status: "replying",
            message: turn.message,
            text: "",
            changesSaved: turn.changesSaved,
          },
        };
    }
  }

  if (turn.status === "replying") {
    const { message, text } = turn;
    switch (event.type) {
      case "text":
        return { ...state, turn: { ...turn, text: text + event.text } };
      case "discard":
        return { ...state, turn: { ...turn, text: "" } };
      case "done":
        return {
          ...state,
          messages: [
            ...state.messages,
            { role: "user", text: message },
            {
              role: "assistant",
              text: event.reply,
              plan: event.plan ?? undefined,
            },
          ],
          lastStored: event.created_at,
          awaitsDeletion: event.awaits_deletion,
          announcement: event.reply,
          turn: { status: "idle" },
        };
      case "error":
        return {
          ...state,
          turn: {
            status: "failed",
            message,
            text,
            reason: event.code,
            changesSaved: turn.changesSaved || event.changes_saved,
            retrying: false,
          },
        };
      case "failed":
        return {
          ...state,
          turn: {
            status: "failed",
            message,
            text,
            reason: event.reason,
            // Nobody knows what the API did after the connection was lost.
            changesSaved: turn.changesSaved || event.reason === "lost",
            retrying: false,
          },
        };
    }
  }

  return state;
}

/** Whether another message can be sent now. */
export function canSend({ history, turn }: Conversation): boolean {
  return (
    history === "ready" &&
    (turn.status === "idle" || (turn.status === "failed" && !turn.retrying))
  );
}

/** Whether the last message is a question about a deletion. */
export function asksDeletion({ awaitsDeletion, turn }: Conversation): boolean {
  return awaitsDeletion && turn.status === "idle";
}

/** Whether the last message proposes a plan, which can still be confirmed. */
export function asksPlan({ messages, turn }: Conversation): boolean {
  return messages.at(-1)?.plan !== undefined && turn.status === "idle";
}

/** Instant of the review that nobody has answered, or null if there is none. */
export function pendingReview(state: Conversation): string | null {
  return state.messages.at(-1)?.review ? state.lastStored : null;
}

// An answer that was requested before the last reply would remove it.
function hasNews(state: Conversation, stored: StoredMessage[]): boolean {
  if (state.history !== "ready") return true;
  const last = stored.at(-1);
  return (
    last !== undefined &&
    (state.lastStored === null ||
      Date.parse(last.created_at) > Date.parse(state.lastStored))
  );
}

function show(state: Conversation, stored: StoredMessage[]): Conversation {
  const last = stored.at(-1);
  return {
    ...state,
    history: "ready",
    messages: stored.map(({ role, text, plan, review }) => ({
      role,
      text,
      plan: plan ?? undefined,
      review,
    })),
    lastStored: last?.created_at ?? null,
    awaitsDeletion: last?.awaits_deletion ?? false,
    turn: { status: "idle" },
  };
}

function unanswered(turn: Turn): Message[] {
  if (turn.status !== "failed") return [];
  const message: Message = { role: "user", text: turn.message };
  return turn.text
    ? [message, { role: "assistant", text: turn.text, incomplete: true }]
    : [message];
}
