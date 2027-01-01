import type { ConversationEvent, StoredMessage } from "./conversation";
import { readEvents } from "./stream";

type Dispatch = (event: ConversationEvent) => void;

export async function loadConversation(dispatch: Dispatch): Promise<void> {
  dispatch({ type: "load" });
  const messages = await requestMessages();
  if (messages === "expired") dispatch({ type: "expired" });
  else if (messages === "unavailable") dispatch({ type: "load-failed" });
  else dispatch({ type: "loaded", messages });
}

/** Show what was stored since the last time. A failure changes nothing. */
export async function refreshConversation(dispatch: Dispatch): Promise<void> {
  const messages = await requestMessages();
  if (Array.isArray(messages)) dispatch({ type: "refreshed", messages });
}

export async function sendMessage(
  message: string,
  dispatch: Dispatch,
): Promise<void> {
  dispatch({ type: "send", message });
  await requestReply(message, dispatch);
}

/** Send a message again, unless it was answered after the connection was lost. */
export async function retryMessage(
  message: string,
  lastStored: string | null,
  dispatch: Dispatch,
): Promise<void> {
  dispatch({ type: "retry" });
  const messages = await requestMessages();
  if (messages === "expired") return dispatch({ type: "expired" });
  if (messages === "unavailable") return dispatch({ type: "retry-failed" });

  const known = lastStored === null ? -Infinity : Date.parse(lastStored);
  const answered = messages.some(
    ({ role, text, created_at }) =>
      role === "user" && text === message && Date.parse(created_at) > known,
  );
  if (answered) return dispatch({ type: "answered", messages });

  dispatch({ type: "resend" });
  await requestReply(message, dispatch);
}

async function requestMessages(): Promise<
  StoredMessage[] | "expired" | "unavailable"
> {
  try {
    const response = await fetch("/api/messages", { cache: "no-store" });
    if (isExpired(response)) return "expired";
    if (!response.ok) return "unavailable";
    return (await response.json()) as StoredMessage[];
  } catch {
    return "unavailable";
  }
}

async function requestReply(message: string, dispatch: Dispatch): Promise<void> {
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    if (isExpired(response)) return dispatch({ type: "expired" });
    if (!response.ok || !response.body) {
      return dispatch({ type: "failed", reason: "unavailable" });
    }
    for await (const event of readEvents(response.body)) {
      dispatch(event);
      if (event.type === "done" || event.type === "error") return;
    }
  } catch {
    // The same as a stream without a final event: the connection was lost.
  }
  dispatch({ type: "failed", reason: "lost" });
}

// The server closes the session with both statuses.
function isExpired(response: Response): boolean {
  return response.status === 401 || response.status === 403;
}
