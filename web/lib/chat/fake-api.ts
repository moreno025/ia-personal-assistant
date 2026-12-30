import { vi } from "vitest";

import type { StoredMessage } from "./conversation";
import type { StreamEvent } from "./events";

type Answer = () => Response | Promise<Response>;

/** Simulate the Route Handlers of the chat. The last answer of each one is repeated. */
export function fakeApi(answers: { messages?: Answer[]; chat?: Answer[] }) {
  const pending = { messages: [], chat: [], ...answers };
  const calls: string[] = [];
  const sent: string[] = [];

  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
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
): [StoredMessage, StoredMessage] {
  const at = (second: number) => new Date(Date.UTC(2026, 11, 30, 18, minute, second));
  return [
    {
      role: "user",
      text: message,
      created_at: at(0).toISOString(),
      awaits_deletion: false,
    },
    {
      role: "assistant",
      text: reply,
      created_at: at(5).toISOString(),
      awaits_deletion,
    },
  ];
}
