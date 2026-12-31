import type { Rejection, Task } from "./agenda";
import type { NewTask } from "./client";
import { mondayOf } from "./dates";

/** What is written in the form. An empty field is an empty text. */
export type FormValues = {
  title: string;
  date: string;
  wholeWeek: boolean;
  time: string;
  duration: string;
};

/** Suggest the day on screen, or today if it has passed. */
export function emptyValues(day: string, today: string): FormValues {
  return {
    title: "",
    date: day < today ? today : day,
    wholeWeek: false,
    time: "",
    duration: "",
  };
}

export function valuesOf(task: Task): FormValues {
  return {
    title: task.title,
    date: task.date,
    wholeWeek: task.whole_week,
    time: task.time ?? "",
    duration: task.duration_minutes?.toString() ?? "",
  };
}

/** Build the task, or tell what the API could not even read. */
export function toTask(values: FormValues): NewTask | Rejection {
  const duration = values.duration.trim();
  if (!values.date) return "missing_day";
  if (duration && !/^\d{1,9}$/.test(duration)) return "invalid_duration";
  return {
    title: values.title.trim(),
    date: values.wholeWeek ? mondayOf(values.date) : values.date,
    whole_week: values.wholeWeek,
    time: values.wholeWeek ? null : values.time || null,
    duration_minutes: duration ? Number(duration) : null,
  };
}

/** Only what is different, or null if everything is the same. */
export function changesOf(before: Task, after: NewTask): Partial<NewTask> | null {
  const changes: Partial<NewTask> = {};
  if (after.title !== before.title) changes.title = after.title;
  // For the API, a date without the week is a day: they travel together.
  if (after.date !== before.date || after.whole_week !== before.whole_week) {
    changes.date = after.date;
    changes.whole_week = after.whole_week;
  }
  if (after.time !== before.time) changes.time = after.time;
  if (after.duration_minutes !== before.duration_minutes) {
    changes.duration_minutes = after.duration_minutes;
  }
  return Object.keys(changes).length ? changes : null;
}
