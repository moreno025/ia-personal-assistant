import { vi } from "vitest";

import type { StoredMessage } from "./conversation";
import type { StreamEvent } from "./events";
import type { Plan } from "./plan";

type Answer = () => Response | Promise<Response>;

type Tasks = { answer: (path: string, init?: RequestInit) => Promise<Response> };

/**
 * Simulate the Route Handlers of the chat. The last answer of each one is repeated.
 * The requests of the tasks go to `tasks`, and there is no phrase of today.
 */
export function fakeApi(
  answers: { messages?: Answer[]; chat?: Answer[] },
  tasks?: Tasks,
) {
  const pending = { messages: [], chat: [], ...answers };
  const calls: string[] = [];
  const sent: string[] = [];

  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (tasks && /^\/api\/(agenda|tasks)/.test(path)) {
      return tasks.answer(path, init);
    }
    if (path === "/api/phrases/today") return Response.json({ phrase: null });
    calls.push(path);
    if (path === "/api/chat") {
      sent.push((JSON.parse(String(init?.body)) as { message: string }).message);
    }
    const queue: Answer[] =
      path === "/api/chat" ? pending.chat : pending.messages;
    const answer = queue.length > 1 ? queue.shift() : queue[0];
    if (!answer) throw new Error(`Unexpected request: ${path}`);
    return answer();
  });
  return { calls, sent };
}

export const PLAN: Plan = {
  date: "2027-01-13",
  start: "09:00",
  end: "21:00",
  entries: [
    {
      title: "Dentista",
      time: "10:00",
      duration_minutes: null,
      fixed: true,
      duration_proposed: false,
    },
    {
      title: "Comprar leche",
      time: "12:00",
      duration_minutes: 30,
      fixed: false,
      duration_proposed: true,
    },
    {
      title: "Gimnasio",
      time: "18:00",
      duration_minutes: 90,
      fixed: false,
      duration_proposed: false,
    },
  ],
};

export const status = (code: number) => () => new Response(null, { status: code });

export const stored =
  (...messages: StoredMessage[]) =>
  () =>
    Response.json(messages);

export const events =
  (...list: StreamEvent[]) =>
  () =>
    new Response(list.map((event) => `${JSON.stringify(event)}\n`).join(""));

export const noConnection = () => {
  throw new TypeError("Failed to fetch");
};

/** A reply whose events are sent, and whose connection is cut, by the test. */
export function openReply() {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const body = new ReadableStream<Uint8Array>({
    start: (created) => {
      controller = created;
    },
  });
  return {
    answer: () => new Response(body),
    send: (event: StreamEvent) =>
      controller.enqueue(new TextEncoder().encode(`${JSON.stringify(event)}\n`)),
    cut: () => controller.error(new TypeError("network error")),
  };
}

export function exchange(
  message: string,
  reply: string,
  minute: number,
  awaits_deletion = false,
  plan: Plan | null = null,
): [StoredMessage, StoredMessage] {
  const at = (second: number) => new Date(Date.UTC(2026, 11, 30, 18, minute, second));
  return [
    {
      role: "user",
      text: message,
      created_at: at(0).toISOString(),
      awaits_deletion: false,
      plan: null,
      review: false,
    },
    {
      role: "assistant",
      text: reply,
      created_at: at(5).toISOString(),
      awaits_deletion,
      plan,
      review: false,
    },
  ];
}

/** The message that the assistant writes at night, without a question. */
export const reviewMessage = (text: string, minute: number): StoredMessage => ({
  role: "assistant",
  text,
  created_at: new Date(Date.UTC(2026, 11, 30, 21, minute)).toISOString(),
  awaits_deletion: false,
  plan: null,
  review: true,
});
