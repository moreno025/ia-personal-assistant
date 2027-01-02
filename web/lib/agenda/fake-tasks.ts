import { vi } from "vitest";

import type { Task } from "./agenda";
import { addDays, mondayOf } from "./dates";

export const TODAY = "2026-12-31";

export const task = (title: string, content: Partial<Task> = {}): Task => ({
  id: title,
  title,
  date: TODAY,
  whole_week: false,
  time: null,
  duration_minutes: null,
  status: "pending",
  ...content,
});

const lastDay = (item: Task) =>
  item.whole_week ? addDays(item.date, 6) : item.date;

/** Simulate the Route Handlers of the tasks, with their tasks in memory. */
export function fakeTasks(...initial: Task[]) {
  const server = {
    today: TODAY,
    tasks: initial,
    /** Changes received, with their address. */
    changes: [] as unknown[],
    /** Days requested. Null is today. */
    loads: [] as (string | null)[],
    /** Answers used, one by one, instead of the usual one. */
    nextChange: [] as (() => Response | Promise<Response>)[],
    nextLoad: [] as (() => Response | Promise<Response>)[],
    answer,
  };

  function agenda(day: string): Response {
    const { today, tasks } = server;
    return Response.json({
      today,
      tasks: tasks
        .filter((item) =>
          item.whole_week ? item.date === mondayOf(day) : item.date === day,
        )
        .sort((a, b) => (a.time ?? "").localeCompare(b.time ?? "")),
      overdue: tasks.filter(
        (item) => item.status === "pending" && lastDay(item) < today,
      ),
    });
  }

  async function answer(path: string, init?: RequestInit): Promise<Response> {
    const url = new URL(path, "https://app.example.com");
    if (url.pathname === "/api/agenda") {
      const day = url.searchParams.get("start");
      server.loads.push(day);
      return server.nextLoad.shift()?.() ?? agenda(day ?? server.today);
    }

    const id = decodeURIComponent(url.pathname.split("/")[3] ?? "");
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    server.changes.push([init?.method, ...(id ? [id] : []), body].filter(Boolean));
    const other = server.nextChange.shift();
    if (other) return other();
    if (init?.method === "POST") {
      server.tasks = [...server.tasks, task(body.title, body)];
      return Response.json({}, { status: 201 });
    }
    if (!server.tasks.some((item) => item.id === id)) {
      return new Response(null, { status: 404 });
    }
    server.tasks =
      init?.method === "DELETE"
        ? server.tasks.filter((item) => item.id !== id)
        : server.tasks.map((item) =>
            item.id === id
              ? { ...item, ...("date" in body && { whole_week: false }), ...body }
              : item,
          );
    return Response.json({});
  }

  vi.stubGlobal("fetch", answer);
  return server;
}

/** jsdom has no modal dialogs. This keeps only what the forms and panels need. */
export function fakeDialogs() {
  let before: Element | null = null;
  Object.assign(HTMLDialogElement.prototype, {
    showModal(this: HTMLDialogElement) {
      before = document.activeElement;
      this.open = true;
      this.querySelector<HTMLElement>("input, button")?.focus();
      this.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !event.defaultPrevented) this.close();
      });
    },
    close(this: HTMLDialogElement) {
      this.open = false;
      if (before instanceof HTMLElement) before.focus();
      this.dispatchEvent(new Event("close"));
    },
  });
}
