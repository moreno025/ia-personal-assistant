/** A task as the API sends it. The date of a week is its Monday. */
export type Task = {
  id: string;
  title: string;
  date: string;
  whole_week: boolean;
  time: string | null;
  duration_minutes: number | null;
  status: "pending" | "done" | "skipped";
};

export type Agenda = { today: string; tasks: Task[]; overdue: Task[] };

/** Reasons of the API that the page can explain. */
export const REJECTIONS = [
  "invalid_title",
  "invalid_duration",
  "missing_day",
  "past_date",
  "duplicate",
  "not_pending",
] as const;

export type Rejection = (typeof REJECTIONS)[number];

export function isRejection(code: unknown): code is Rejection {
  return REJECTIONS.some((known) => known === code);
}

export type ChangeResult =
  | "saved"
  | "gone"
  | "unavailable"
  | "expired"
  | Rejection;

export type Notice = "notSaved" | "gone" | "changed";

export type AgendaState = {
  /** Null follows today, also when the day changes. */
  day: string | null;
  today: string | null;
  /** Null until the tasks of the chosen day arrive. */
  agenda: Agenda | null;
  load: "loading" | "ready" | "failed";
  lastLoad: number;
  /** Tasks with a change that has not been confirmed yet. */
  saving: string[];
  notice: Notice | null;
  expired: boolean;
};

export type AgendaEvent =
  | { type: "show-day"; day: string }
  | { type: "load"; number: number }
  | { type: "loaded"; number: number; agenda: Agenda }
  | { type: "load-failed"; number: number }
  | { type: "change"; id: string | null }
  | { type: "changed"; result: ChangeResult; inForm: boolean }
  | { type: "settled"; id: string | null }
  | { type: "expired" };

export const EMPTY_AGENDA: AgendaState = {
  day: null,
  today: null,
  agenda: null,
  load: "loading",
  lastLoad: 0,
  saving: [],
  notice: null,
  expired: false,
};

export function reduceAgenda(
  state: AgendaState,
  event: AgendaEvent,
): AgendaState {
  switch (event.type) {
    case "show-day":
      return {
        ...state,
        day: event.day === state.today ? null : event.day,
        agenda: null,
        notice: null,
      };
    case "load":
      return { ...state, load: "loading", lastLoad: event.number };
    case "loaded": {
      if (event.number !== state.lastLoad) return state;
      const { today } = event.agenda;
      return {
        ...state,
        day: state.day === today ? null : state.day,
        today,
        agenda: event.agenda,
        load: "ready",
        expired: false,
      };
    }
    case "load-failed":
      return event.number === state.lastLoad
        ? { ...state, load: "failed" }
        : state;
    case "change":
      return {
        ...state,
        saving: event.id ? [...state.saving, event.id] : state.saving,
        notice: null,
      };
    case "changed":
      return {
        ...state,
        notice: noticeOf(event.result, event.inForm),
        expired: event.result === "expired",
      };
    case "settled":
      return { ...state, saving: state.saving.filter((id) => id !== event.id) };
    case "expired":
      return { ...state, expired: true };
  }
}

/** The form explains by itself what can be corrected in it. */
function noticeOf(result: ChangeResult, inForm: boolean): Notice | null {
  switch (result) {
    case "saved":
    case "expired":
      return null;
    case "gone":
      return "gone";
    case "not_pending":
      return "changed";
    default:
      return inForm ? null : "notSaved";
  }
}

export function groupTasks(tasks: Task[]) {
  return {
    timed: tasks.filter((task) => task.time !== null),
    untimed: tasks.filter((task) => task.time === null && !task.whole_week),
    week: tasks.filter((task) => task.whole_week),
  };
}
