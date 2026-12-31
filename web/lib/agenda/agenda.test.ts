import { expect, test } from "vitest";

import {
  type Agenda,
  type AgendaEvent,
  type ChangeResult,
  EMPTY_AGENDA,
  groupTasks,
  type Notice,
  reduceAgenda,
  type Task,
} from "./agenda";

const task = (id: string, content: Partial<Task> = {}): Task => ({
  id,
  title: id,
  date: "2030-01-15",
  whole_week: false,
  time: null,
  duration_minutes: null,
  status: "pending",
  ...content,
});

const agenda = (today = "2030-01-15", ...tasks: Task[]): Agenda => ({
  today,
  tasks,
  overdue: [],
});

const after = (...events: AgendaEvent[]) => events.reduce(reduceAgenda, EMPTY_AGENDA);

const load = (number: number): AgendaEvent => ({ type: "load", number });
const loaded = (number: number, content = agenda()): AgendaEvent => ({
  type: "loaded",
  number,
  agenda: content,
});

test("the tasks are separated in three groups and keep their order", () => {
  const groups = groupTasks([
    task("a"),
    task("b", { time: "00:00" }),
    task("c", { time: "10:00" }),
    task("d", { whole_week: true }),
  ]);
  const ids = (tasks: Task[]) => tasks.map(({ id }) => id);
  expect(ids(groups.timed)).toEqual(["b", "c"]);
  expect(ids(groups.untimed)).toEqual(["a"]);
  expect(ids(groups.week)).toEqual(["d"]);
});

test("another day does not show the tasks of the previous one", () => {
  const state = after(load(1), loaded(1, agenda("2030-01-15", task("a"))), {
    type: "show-day",
    day: "2030-01-16",
  });
  expect(state).toMatchObject({
    day: "2030-01-16",
    today: "2030-01-15",
    agenda: null,
  });
});

test("only the answer of the last load is used", () => {
  const last = agenda("2030-01-15", task("third"));
  const events = [load(1), load(2), load(3), loaded(3, last)];
  expect(after(...events, loaded(1), loaded(2)).agenda).toBe(last);
  expect(after(...events, { type: "load-failed", number: 2 }).load).toBe("ready");
  expect(after(load(1), load(2), loaded(1)).agenda).toBeNull();
});

test("today follows the change of day, and a chosen day stays", () => {
  const nextDay = loaded(2, agenda("2030-01-16"));
  expect(after(load(1), loaded(1), load(2), nextDay)).toMatchObject({
    day: null,
    today: "2030-01-16",
  });
  const friday: AgendaEvent = { type: "show-day", day: "2030-01-18" };
  expect(after(load(1), loaded(1), friday, load(2), nextDay).day).toBe("2030-01-18");
});

test("choosing today, or waiting for the chosen day, follows today again", () => {
  const show = (day: string): AgendaEvent => ({ type: "show-day", day });
  const start = [load(1), loaded(1)];
  expect(after(...start, show("2030-01-16"), show("2030-01-15")).day).toBeNull();
  expect(
    after(...start, show("2030-01-16"), load(2), loaded(2, agenda("2030-01-16"))).day,
  ).toBeNull();
});

test("a failed load keeps the tasks that are already on screen", () => {
  const content = agenda("2030-01-15", task("a"));
  const state = after(load(1), loaded(1, content), load(2), {
    type: "load-failed",
    number: 2,
  });
  expect(state).toMatchObject({ load: "failed", agenda: content });
});

test("a task is being saved until the tasks are loaded again", () => {
  const change: AgendaEvent[] = [
    { type: "change", id: "a" },
    { type: "change", id: "b" },
    { type: "changed", result: "saved", inForm: false },
  ];
  expect(after(...change).saving).toEqual(["a", "b"]);
  expect(after(...change, { type: "settled", id: "a" }).saving).toEqual(["b"]);
});

test.each<[ChangeResult, boolean, Notice | null]>([
  ["saved", false, null],
  ["unavailable", false, "notSaved"],
  ["unavailable", true, null],
  ["duplicate", true, null],
  ["past_date", false, "notSaved"],
  ["gone", false, "gone"],
  ["gone", true, "gone"],
  ["not_pending", true, "changed"],
])("the result %s, in the form %s, is noticed as %s", (result, inForm, notice) => {
  const state = after({ type: "changed", result, inForm });
  expect(state.notice).toBe(notice);
  expect(state.expired).toBe(false);
});

test("an expired session is remembered until the tasks can be loaded", () => {
  const expired = { type: "changed", result: "expired", inForm: false } as const;
  expect(after(expired).expired).toBe(true);
  expect(after({ type: "expired" }).expired).toBe(true);
  expect(after(expired, load(1), loaded(1)).expired).toBe(false);
});
