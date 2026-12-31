import { expect, test } from "vitest";

import type { StreamEvent } from "./events";
import { readEvents } from "./stream";

const events: StreamEvent[] = [
  { type: "text", text: "Mañana, " },
  { type: "text", text: "sí 🌸" },
  {
    type: "done",
    reply: "Mañana, sí 🌸",
    created_at: "2026-12-30T18:00:00Z",
    awaits_deletion: false,
    plan: null,
  },
];
const bytes = new TextEncoder().encode(
  events.map((event) => `${JSON.stringify(event)}\n`).join(""),
);

function streamOf(...pieces: Uint8Array[]): ReadableStream<Uint8Array> {
  return new ReadableStream({
    start(controller) {
      for (const piece of pieces) controller.enqueue(piece);
      controller.close();
    },
  });
}

async function readAll(body: ReadableStream<Uint8Array>): Promise<StreamEvent[]> {
  const received: StreamEvent[] = [];
  for await (const event of readEvents(body)) received.push(event);
  return received;
}

test("several lines can arrive together", async () => {
  expect(await readAll(streamOf(bytes))).toEqual(events);
});

test("a line or a letter can be cut in any position", async () => {
  for (let cut = 1; cut < bytes.length; cut++) {
    const body = streamOf(bytes.slice(0, cut), bytes.slice(cut));
    expect(await readAll(body), `cut in ${cut}`).toEqual(events);
  }
});

test("the bytes can arrive one by one", async () => {
  const body = streamOf(...Array.from(bytes, (byte) => Uint8Array.of(byte)));
  expect(await readAll(body)).toEqual(events);
});

test("an event is given before the next one arrives", async () => {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const body = new ReadableStream<Uint8Array>({
    start: (created) => {
      controller = created;
    },
  });
  const reading = readEvents(body)[Symbol.asyncIterator]();
  controller.enqueue(new TextEncoder().encode('{"type":"discard"}\n'));
  expect((await reading.next()).value).toEqual({ type: "discard" });
  controller.close();
  expect((await reading.next()).done).toBe(true);
});

test("a last line that was cut off is ignored", async () => {
  const end = bytes.indexOf(10) + 1;
  expect(await readAll(streamOf(bytes.slice(0, end + 9)))).toEqual([events[0]]);
});

test("an empty reply has no events", async () => {
  expect(await readAll(streamOf())).toEqual([]);
});
