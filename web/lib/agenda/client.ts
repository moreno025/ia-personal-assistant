import {
  type Agenda,
  type AgendaEvent,
  type ChangeResult,
  isRejection,
  type Task,
} from "./agenda";

export type NewTask = Omit<Task, "id" | "status">;

export type TaskChange = Partial<NewTask> | { status: Task["status"] };

export type Change =
  | { method: "POST"; body: NewTask }
  | { method: "PATCH"; id: string; body: TaskChange }
  | { method: "DELETE"; id: string };

/** Load a day, or today with null. Only the answer with the last number counts. */
export async function loadAgenda(
  day: string | null,
  number: number,
  dispatch: (event: AgendaEvent) => void,
): Promise<void> {
  dispatch({ type: "load", number });
  try {
    const response = await fetch(
      day === null ? "/api/agenda" : `/api/agenda?start=${day}&end=${day}`,
      { cache: "no-store" },
    );
    if (isExpired(response)) return dispatch({ type: "expired" });
    if (response.ok) {
      const agenda = (await response.json()) as Agenda;
      return dispatch({ type: "loaded", number, agenda });
    }
  } catch {
    // The same as an API that is not available.
  }
  dispatch({ type: "load-failed", number });
}

export async function sendChange(change: Change): Promise<ChangeResult> {
  try {
    const response = await fetch(
      "id" in change ? `/api/tasks/${change.id}` : "/api/tasks",
      {
        method: change.method,
        ...("body" in change && {
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(change.body),
        }),
      },
    );
    if (response.ok) return "saved";
    if (isExpired(response)) return "expired";
    if (response.status === 404) return "gone";
    if (response.status === 422) {
      const { code } = (await response.json()) as { code?: unknown };
      if (isRejection(code)) return code;
    }
  } catch {
    // Nobody knows whether it was saved: the tasks are loaded again.
  }
  return "unavailable";
}

// The server closes the session with both statuses.
function isExpired(response: Response): boolean {
  return response.status === 401 || response.status === 403;
}
