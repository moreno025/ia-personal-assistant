import {
  isMemoryRejection,
  type MemoriesEvent,
  type Memory,
  type MemoryChange,
  type Problem,
  type Remembered,
} from "./memories";

type Dispatch = (event: MemoriesEvent) => void;

export async function loadMemories(dispatch: Dispatch): Promise<void> {
  dispatch({ type: "load" });
  try {
    const response = await fetch("/api/memories", { cache: "no-store" });
    if (isExpired(response)) return dispatch({ type: "load-expired" });
    if (response.ok) {
      const remembered = (await response.json()) as Remembered;
      return dispatch({ type: "loaded", remembered });
    }
  } catch {
    // The same as an API that is not available.
  }
  dispatch({ type: "load-failed" });
}

/** Return whether the form can be closed: saved, or there is nothing to correct. */
export async function correctMemory(
  id: string,
  change: MemoryChange,
  dispatch: Dispatch,
): Promise<boolean> {
  return send(id, dispatch, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(change),
  });
}

/** Return whether the memory does not exist anymore. */
export async function deleteMemory(
  id: string,
  dispatch: Dispatch,
): Promise<boolean> {
  return send(id, dispatch, { method: "DELETE" });
}

async function send(
  id: string,
  dispatch: Dispatch,
  init: RequestInit,
): Promise<boolean> {
  dispatch({ type: "change" });
  let reason: Problem = "unavailable";
  try {
    const response = await fetch(`/api/memories/${id}`, init);
    if (response.ok) {
      dispatch(
        init.method === "DELETE"
          ? { type: "deleted", id }
          : { type: "corrected", memory: (await response.json()) as Memory },
      );
      return true;
    }
    if (response.status === 404) {
      dispatch({ type: "gone", id });
      return true;
    }
    if (isExpired(response)) reason = "expired";
    if (response.status === 422) {
      const { code } = (await response.json()) as { code?: unknown };
      if (isMemoryRejection(code)) reason = code;
    }
  } catch {
    // Nobody knows whether it was saved. Trying again is harmless.
  }
  dispatch({ type: "not-saved", id, reason });
  return false;
}

// The server closes the session with both statuses.
function isExpired(response: Response): boolean {
  return response.status === 401 || response.status === 403;
}
