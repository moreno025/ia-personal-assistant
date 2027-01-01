import { readFileSync } from "node:fs";

import { expect, test, vi } from "vitest";

const source = readFileSync(new URL("./public/sw.js", import.meta.url), "utf8");

type Handler = (event: Record<string, unknown>) => void;

/** Run the script in an invented browser, which has the given windows open. */
function start(windows: { focus: () => unknown; postMessage: () => unknown }[] = []) {
  const handlers: Record<string, Handler> = {};
  const browser = {
    addEventListener: (type: string, handler: Handler) => {
      handlers[type] = handler;
    },
    registration: { showNotification: vi.fn(async () => {}) },
    clients: {
      matchAll: vi.fn(async () => windows),
      openWindow: vi.fn(async () => {}),
    },
  };
  new Function("self", source)(browser);

  /** Send an event and wait for what the browser is asked to wait for. */
  async function send(type: string, event: Record<string, unknown>) {
    const work: Promise<unknown>[] = [];
    handlers[type]({
      ...event,
      waitUntil: (promise: Promise<unknown>) => work.push(promise),
    });
    expect(work).toHaveLength(1);
    await work[0];
  }
  return { browser, handlers, send };
}

const openWindow = () => ({ focus: vi.fn(), postMessage: vi.fn() });

const contentOf = (text: string) => ({ json: () => JSON.parse(text) });

test("a notification shows the text that it brings", async () => {
  const { browser, send } = start();

  await send("push", {
    data: contentOf('{"title":"Revisión del día","body":"Ya puedes verla."}'),
  });

  expect(browser.registration.showNotification.mock.calls).toEqual([
    ["Revisión del día", expect.objectContaining({ body: "Ya puedes verla." })],
  ]);
});

test.each([
  ["nothing", null],
  ["something that is not JSON", contentOf("<html>")],
  ["null", contentOf("null")],
  ["no title", contentOf('{"body":"x"}')],
  ["an empty title", contentOf('{"title":"","body":"x"}')],
  ["a body that is not a text", contentOf('{"title":"x","body":1}')],
])("a push with %s also shows a notification", async (_, data) => {
  const { browser, send } = start();

  await send("push", { data });

  expect(browser.registration.showNotification.mock.calls).toEqual([
    ["Asistente", expect.objectContaining({ body: "" })],
  ]);
});

test("pressing it with the app closed opens the app", async () => {
  const { browser, send } = start();
  const close = vi.fn();

  await send("notificationclick", { notification: { close } });

  expect(close).toHaveBeenCalledOnce();
  expect(browser.clients.openWindow.mock.calls).toEqual([["/"]]);
});

test("pressing it with the app open shows that window and tells it", async () => {
  const [recent, other] = [openWindow(), openWindow()];
  const { browser, send } = start([recent, other]);

  await send("notificationclick", { notification: { close: vi.fn() } });

  expect(browser.clients.matchAll).toHaveBeenCalledWith({
    type: "window",
    includeUncontrolled: true,
  });
  expect(recent.focus).toHaveBeenCalledOnce();
  expect(recent.postMessage.mock.calls).toEqual([
    [{ type: "notification-pressed" }],
  ]);
  expect(other.focus).not.toHaveBeenCalled();
  expect(browser.clients.openWindow).not.toHaveBeenCalled();
});

test("it keeps nothing, so it cannot serve an old version of the app", () => {
  expect(Object.keys(start().handlers).sort()).toEqual([
    "notificationclick",
    "push",
  ]);
});
