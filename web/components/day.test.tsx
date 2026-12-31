// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Task } from "@/lib/agenda/agenda";
import { fakeDialogs, fakeTasks, task, TODAY } from "@/lib/agenda/fake-tasks";
import { textsFor } from "@/lib/texts";

import { Day } from "./day";
import { useAgenda } from "./use-agenda";

const texts = textsFor("es");

const TOMORROW = "2027-01-01";
const FRIDAY = TOMORROW;
const YESTERDAY = "2026-12-30";
const THIS_WEEK = "2026-12-28";

const agenda = texts.agenda;
const form = agenda.form;
const user = userEvent.setup();

beforeEach(fakeDialogs);

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function Panel() {
  return <Day controls={useAgenda()} />;
}

async function open(...tasks: Task[]) {
  const server = fakeTasks(...tasks);
  render(<Panel />);
  await waitFor(() => expect(screen.queryByText(agenda.loading)).toBeNull());
  return server;
}

const failure = (status: number, code?: string) => () =>
  new Response(code && JSON.stringify({ code }), { status });

/** An answer that the test gives when it wants. */
function later() {
  let give!: (response: Response) => void;
  const response = new Promise<Response>((resolve) => {
    give = resolve;
  });
  return { answer: () => response, give };
}

const button = (name: string) => screen.getByRole("button", { name });
const press = (name: string) => user.click(button(name));
const heading = () => screen.getByRole("heading", { level: 2 });
const box = (title: string) =>
  screen.getByRole<HTMLInputElement>("checkbox", { name: agenda.done(title) });
/** The tasks of a group, or null if it is not shown. */
const group = (name: keyof typeof agenda.groups) => {
  const found = screen.queryByRole("region", { name: agenda.groups[name] });
  return found && within(found).getAllByRole("listitem").map((i) => i.textContent);
};
const openTask = (title: string) =>
  user.click(screen.getByRole("button", { name: new RegExp(title) }));
const input = (label: string) => screen.getByLabelText<HTMLInputElement>(label);
const save = () => press(form.save);
const dialogIsClosed = () =>
  waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

test("today is shown in three groups, with the time and the duration", async () => {
  const server = await open(
    task("Cena", { time: "21:00", duration_minutes: 90 }),
    task("Dentista", { time: "10:00", status: "done" }),
    task("Pan", { duration_minutes: 45 }),
    task("Gimnasio", { status: "skipped" }),
    task("Leche", { date: THIS_WEEK, whole_week: true }),
    task("Mañana", { date: TOMORROW }),
  );
  expect(server.loads).toEqual([null]);
  expect(heading().textContent).toBe("Hoy");
  expect(screen.getByText("jueves, 31 de diciembre")).toBeDefined();
  expect(group("timed")).toEqual(["10:00DentistaHecha", "21:00Cena1 h 30 min"]);
  expect(group("untimed")).toEqual(["Pan45 min", "GimnasioOmitida"]);
  expect(group("week")).toEqual(["Leche"]);
  expect(group("overdue")).toBeNull();
  expect(box("Dentista").checked).toBe(true);
  expect(box("Gimnasio").checked).toBe(false);
});

test("a day without tasks says so and offers to add one", async () => {
  await open();
  expect(screen.getByText(agenda.empty)).toBeDefined();
  expect(button(agenda.add)).toBeDefined();
});

test("tasks that cannot be loaded do not look like an empty day", async () => {
  const server = fakeTasks(task("Pan"));
  server.nextLoad = [failure(503)];
  render(<Panel />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    agenda.loadFailed,
  );
  expect(screen.queryByText(agenda.empty)).toBeNull();
  await press(agenda.loadAgain);
  expect(await screen.findByText("Pan")).toBeDefined();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("the user goes to the next day and back to today", async () => {
  await open(task("Pan"), task("Cena", { date: TOMORROW }));
  expect(screen.queryByRole("button", { name: agenda.backToToday })).toBeNull();

  await press(agenda.next);
  expect(await screen.findByText("Cena")).toBeDefined();
  expect(heading().textContent).toBe("Mañana");
  expect(screen.getByText("viernes, 1 de enero de 2027")).toBeDefined();
  expect(screen.queryByText("Pan")).toBeNull();

  await press(agenda.backToToday);
  expect(await screen.findByText("Pan")).toBeDefined();
  await press(agenda.previous);
  expect(heading().textContent).toBe("Ayer");
});

test("a late answer does not replace the tasks of the last day", async () => {
  const server = await open(task("Tercero", { date: "2027-01-03" }));
  const first = later();
  server.nextLoad = [first.answer];
  for (let days = 0; days < 3; days += 1) await press(agenda.next);
  expect(await screen.findByText("Tercero")).toBeDefined();

  first.give(Response.json({ today: TODAY, tasks: [task("Tarde")], overdue: [] }));
  await new Promise((resolve) => setTimeout(resolve));
  expect(screen.queryByText("Tarde")).toBeNull();
  expect(heading().textContent).toBe("domingo");
});

test("the box completes a task and sets it back to pending", async () => {
  const server = await open(task("Pan"));
  await user.click(box("Pan"));
  await waitFor(() => expect(box("Pan").checked).toBe(true));
  await waitFor(() =>
    expect(box("Pan").getAttribute("aria-disabled")).toBe("false"),
  );
  await user.click(box("Pan"));
  await waitFor(() => expect(box("Pan").checked).toBe(false));
  expect(server.changes).toEqual([
    ["PATCH", "Pan", { status: "done" }],
    ["PATCH", "Pan", { status: "pending" }],
  ]);
});

test("a task is not shown as done, or sent twice, until it is saved", async () => {
  const server = await open(task("Pan"));
  const change = later();
  server.nextChange = [change.answer];
  await user.click(box("Pan"));
  await user.click(box("Pan"));
  expect(box("Pan").checked).toBe(false);
  expect(box("Pan").getAttribute("aria-disabled")).toBe("true");
  expect(server.changes).toHaveLength(1);

  server.tasks = [task("Pan", { status: "done" })];
  change.give(Response.json({}));
  await waitFor(() => expect(box("Pan").checked).toBe(true));
});

test("a change that is not saved shows the real status and says so", async () => {
  const server = await open(task("Pan"));
  server.nextChange = [failure(503)];
  await user.click(box("Pan"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    agenda.notices.notSaved,
  );
  expect(box("Pan").checked).toBe(false);

  await waitFor(() =>
    expect(box("Pan").getAttribute("aria-disabled")).toBe("false"),
  );
  await user.click(box("Pan"));
  await waitFor(() => expect(box("Pan").checked).toBe(true));
  expect(screen.queryByRole("alert")).toBeNull();
});

test("without a session the task is not done and the panel offers to sign in", async () => {
  const server = await open(task("Pan"));
  server.nextChange = [failure(401)];
  await user.click(box("Pan"));
  const link = await screen.findByRole("link", { name: agenda.signIn });
  expect(link.getAttribute("href")).toBe("/login");
  expect(box("Pan").checked).toBe(false);
});

test("a new task suggests the day on screen", async () => {
  const server = await open();
  await press(agenda.next);
  await screen.findByText(agenda.empty);
  await press(agenda.add);
  expect(input(form.day).value).toBe(FRIDAY);
  await user.type(input(form.title), "Comprar pan{Enter}");

  expect(await screen.findByText("Comprar pan")).toBeDefined();
  await dialogIsClosed();
  expect(document.activeElement).toBe(button(agenda.add));
  expect(server.changes).toEqual([
    [
      "POST",
      {
        title: "Comprar pan",
        date: FRIDAY,
        whole_week: false,
        time: null,
        duration_minutes: null,
      },
    ],
  ]);
});

test("the time of a task changes, and only that is sent", async () => {
  const server = await open(
    task("Dentista", { time: "10:00", duration_minutes: 30 }),
  );
  await openTask("Dentista");
  expect(input(form.duration).value).toBe("30");
  await user.clear(input(form.time));
  await user.type(input(form.time), "12:00");
  await save();
  await waitFor(() => expect(group("timed")).toEqual(["12:00Dentista30 min"]));
  await dialogIsClosed();
  expect(document.activeElement?.textContent).toContain("Dentista");
  expect(server.changes).toEqual([["PATCH", "Dentista", { time: "12:00" }]]);
});

test("the time and the duration can be removed", async () => {
  const server = await open(
    task("Dentista", { time: "10:00", duration_minutes: 30 }),
  );
  await openTask("Dentista");
  await user.clear(input(form.time));
  await user.clear(input(form.duration));
  await save();
  await waitFor(() => expect(group("untimed")).toEqual(["Dentista"]));
  expect(server.changes).toEqual([
    ["PATCH", "Dentista", { time: null, duration_minutes: null }],
  ]);
});

test("a task for the week does not allow a time", async () => {
  await open(task("Dentista", { time: "10:00" }));
  await openTask("Dentista");
  await user.click(input(form.wholeWeek));
  expect(input(form.time).disabled).toBe(true);
  expect(input(form.time).value).toBe("");
  expect(screen.getByText("Semana del 28 de diciembre al 3 de enero")).toBeDefined();
  await save();
  await waitFor(() => expect(group("week")).toEqual(["Dentista"]));
});

test("giving a day to a task of this week suggests today, not its Monday", async () => {
  await open(task("Leche", { date: THIS_WEEK, whole_week: true }));
  await openTask("Leche");
  await user.click(input(form.wholeWeek));
  expect(input(form.day).value).toBe(TODAY);
  await save();
  await waitFor(() => expect(group("untimed")).toEqual(["Leche"]));
});

test.each([
  ["past_date", form.errors.past_date],
  ["duplicate", form.errors.duplicate],
  [undefined, form.errors.unavailable],
])("a rejection (%s) is explained and keeps the text", async (code, reason) => {
  const server = await open();
  server.nextChange = [failure(422, code)];
  await press(agenda.add);
  await user.type(input(form.title), "Pan");
  await save();
  expect((await screen.findByRole("alert")).textContent).toBe(reason);
  expect(input(form.title).value).toBe("Pan");

  await save();
  await dialogIsClosed();
  expect(await screen.findByText("Pan")).toBeDefined();
});

test("a duration that is not a number is not sent", async () => {
  const server = await open();
  await press(agenda.add);
  await user.type(input(form.title), "Pan");
  await user.type(input(form.duration), "una hora");
  await save();
  expect(screen.getByRole("alert").textContent).toBe(form.errors.invalid_duration);
  expect(server.changes).toEqual([]);
});

test("closing the form changes nothing", async () => {
  const server = await open(task("Pan"));
  await openTask("Pan");
  await user.type(input(form.title), " integral");
  await press(form.cancel);
  await dialogIsClosed();
  await openTask("Pan");
  expect(input(form.title).value).toBe("Pan");
  await save();
  await dialogIsClosed();
  expect(server.changes).toEqual([]);
});

test("deleting asks first, naming the task", async () => {
  const server = await open(task("Dentista"));
  await openTask("Dentista");
  await press(agenda.delete);
  expect(screen.getByText(agenda.confirmDelete("Dentista"))).toBeDefined();
  expect(document.activeElement).toBe(button(agenda.keep));
  await press(agenda.keep);
  expect(server.changes).toEqual([]);

  await press(agenda.delete);
  await press(agenda.delete);
  expect(await screen.findByText(agenda.empty)).toBeDefined();
  expect(server.changes).toEqual([["DELETE", "Dentista"]]);
  await waitFor(() => expect(document.activeElement).toBe(heading()));
});

test.each(["done", "skipped"] as const)(
  "a %s task only offers to set it back to pending or to delete it",
  async (status) => {
    const server = await open(task("Pan", { status }));
    await openTask("Pan");
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).queryByRole("textbox")).toBeNull();
    expect(
      within(dialog).getAllByRole("button").map((option) => option.textContent),
    ).toEqual([form.reopen, form.close, agenda.delete]);
    await press(form.reopen);
    await waitFor(() => expect(group("untimed")).toEqual(["Pan"]));
    expect(server.changes).toEqual([["PATCH", "Pan", { status: "pending" }]]);
  },
);

test("a task deleted elsewhere closes the form and shows the current tasks", async () => {
  const server = await open(task("Dentista"));
  await openTask("Dentista");
  server.tasks = [task("Pan")];
  await user.type(input(form.title), " nuevo");
  await save();
  expect((await screen.findByRole("alert")).textContent).toBe(agenda.notices.gone);
  await waitFor(() => expect(group("untimed")).toEqual(["Pan"]));
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("a task completed elsewhere is explained too", async () => {
  const server = await open(task("Dentista"));
  await openTask("Dentista");
  server.tasks = [task("Dentista", { status: "done" })];
  server.nextChange = [failure(422, "not_pending")];
  await user.type(input(form.title), " nuevo");
  await save();
  expect((await screen.findByRole("alert")).textContent).toBe(
    agenda.notices.changed,
  );
  await waitFor(() => expect(box("Dentista").checked).toBe(true));
});

const GYM = task("Gimnasio", { date: YESTERDAY, time: "18:00" });
const option = (action: string) => agenda.actionOn(action, "Gimnasio");

test("overdue tasks are apart, with their day or week, and only today", async () => {
  await open(
    task("Leche", { date: "2026-12-21", whole_week: true }),
    GYM,
    task("Pan"),
  );
  const [milk, gym] = group("overdue")!;
  expect(milk).toContain("LecheSemana del 21 al 27 de diciembre");
  expect(gym).toContain("Gimnasiomiércoles, 30 de diciembre");
  expect(group("timed")).toBeNull();
  expect(group("untimed")).toEqual(["Pan"]);

  await press(agenda.next);
  await screen.findByText(agenda.empty);
  expect(group("overdue")).toBeNull();
});

test("an overdue task is moved to today", async () => {
  const server = await open(GYM);
  await press(option(agenda.moveToToday));
  await waitFor(() => expect(group("timed")).toEqual(["18:00Gimnasio"]));
  expect(group("overdue")).toBeNull();
  expect(server.changes).toEqual([["PATCH", "Gimnasio", { date: TODAY }]]);
  await waitFor(() => expect(document.activeElement).toBe(heading()));
});

test("an overdue task is skipped and stays in its day", async () => {
  await open(GYM);
  await press(option(agenda.skip));
  await waitFor(() => expect(group("overdue")).toBeNull());
  await press(agenda.previous);
  await waitFor(() => expect(group("timed")).toEqual(["18:00GimnasioOmitida"]));
});

test("an overdue task is completed", async () => {
  const server = await open(GYM);
  await user.click(box("Gimnasio"));
  await waitFor(() => expect(group("overdue")).toBeNull());
  expect(server.changes).toEqual([["PATCH", "Gimnasio", { status: "done" }]]);
});

test("an overdue task is only deleted after confirming it", async () => {
  const server = await open(GYM);
  await press(option(agenda.delete));
  await press(agenda.keep);
  expect(document.activeElement).toBe(button(option(agenda.delete)));
  expect(server.changes).toEqual([]);

  await press(option(agenda.delete));
  await press(agenda.delete);
  await waitFor(() => expect(group("overdue")).toBeNull());
  expect(server.changes).toEqual([["DELETE", "Gimnasio"]]);
});

test("the next morning the panel shows the new day", async () => {
  const server = await open(task("Pan"));
  server.today = TOMORROW;
  server.tasks = [task("Año nuevo", { date: TOMORROW })];
  document.dispatchEvent(new Event("visibilitychange"));
  expect(await screen.findByText("Año nuevo")).toBeDefined();
  expect(heading().textContent).toBe("Hoy");
  expect(screen.getByText("viernes, 1 de enero")).toBeDefined();
  expect(server.loads).toEqual([null, null]);
});

test("the form can be used only with the keyboard", async () => {
  const server = await open(task("Pan"));
  button(agenda.add).focus();
  await user.keyboard("{Enter}");
  expect(document.activeElement).toBe(input(form.title));
  await user.keyboard("Leche");
  await user.tab();
  await user.tab();
  expect(document.activeElement).toBe(input(form.wholeWeek));
  await user.keyboard(" ");
  await user.tab();
  expect(document.activeElement).toBe(input(form.duration));
  await user.keyboard("15{Enter}");
  await dialogIsClosed();
  expect(document.activeElement).toBe(button(agenda.add));
  expect(server.changes).toEqual([
    [
      "POST",
      {
        title: "Leche",
        date: THIS_WEEK,
        whole_week: true,
        time: null,
        duration_minutes: 15,
      },
    ],
  ]);
});
