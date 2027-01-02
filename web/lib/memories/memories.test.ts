import { afterEach, expect, test, vi } from "vitest";

import { correctMemory, deleteMemory, loadMemories } from "./client";
import { fakeMemories, memory } from "./fake-memories";
import {
  EMPTY_MEMORIES,
  type MemoriesEvent,
  type MemoriesState,
  MEMORY_REJECTIONS,
  reduceMemories,
} from "./memories";

afterEach(() => vi.unstubAllGlobals());

const COFFEE = memory("Café");
const JAPAN = memory("Japón", { kind: "wish", reason: "Por mi abuelo" });
const CHANGE = { kind: "wish", content: "Corea", reason: null } as const;

/** Apply every event, as React does, and remember each state. */
function store() {
  const states: MemoriesState[] = [EMPTY_MEMORIES];
  return {
    states,
    last: () => states.at(-1)!,
    dispatch: (event: MemoriesEvent) => {
      states.push(reduceMemories(states.at(-1)!, event));
    },
  };
}

async function loaded() {
  const server = fakeMemories(COFFEE, JAPAN);
  const all = store();
  await loadMemories(all.dispatch);
  return { server, ...all };
}

const ready = (...memories: (typeof COFFEE)[]) => ({
  load: "ready",
  remembered: { memories, limit: 50 },
  saving: false,
  problem: null,
  gone: false,
});

const noConnection = () => {
  throw new TypeError("Failed to fetch");
};
const status = (code: number) => () => new Response(null, { status: code });

test("the memories are loaded in their order with the limit", async () => {
  const { last } = await loaded();
  expect(last()).toEqual(ready(COFFEE, JAPAN));
});

test.each([status(503), () => new Response("not json"), noConnection])(
  "memories that do not arrive are a failed load, not an empty list",
  async (answer) => {
    fakeMemories().next = [answer];
    const { last, dispatch } = store();
    await loadMemories(dispatch);
    expect(last()).toMatchObject({ load: "failed", remembered: null });
  },
);

test("a correction shows what the API saved, only when it is saved", async () => {
  const { server, states, last, dispatch } = await loaded();
  const saved = { ...JAPAN, ...CHANGE, content: "Corea del Sur" };
  server.next = [() => Response.json(saved)];

  expect(await correctMemory(JAPAN.id, CHANGE, dispatch)).toBe(true);

  expect(server.changes).toEqual([["PATCH", JAPAN.id, CHANGE]]);
  expect(states.at(-2)).toEqual({ ...ready(COFFEE, JAPAN), saving: true });
  expect(last()).toEqual(ready(COFFEE, saved));
});

test("a deleted memory disappears", async () => {
  const { server, last, dispatch } = await loaded();
  expect(await deleteMemory(COFFEE.id, dispatch)).toBe(true);
  expect(server.changes).toEqual([["DELETE", COFFEE.id]]);
  expect(last()).toEqual(ready(JAPAN));
});

test("a memory that was already deleted disappears and it is told", async () => {
  const { server, last, dispatch } = await loaded();
  server.memories = [];

  expect(await deleteMemory(COFFEE.id, dispatch)).toBe(true);
  expect(last()).toEqual({ ...ready(JAPAN), gone: true });
  expect(await correctMemory(JAPAN.id, CHANGE, dispatch)).toBe(true);
  expect(last()).toEqual({ ...ready(), gone: true });
});

test.each([
  ...MEMORY_REJECTIONS.map(
    (code) => [code, () => Response.json({ code }, { status: 422 })] as const,
  ),
  ["unavailable", status(422)] as const,
  ["unavailable", status(503)] as const,
  ["unavailable", noConnection] as const,
  ["expired", status(401)] as const,
  ["expired", status(403)] as const,
])("a change that is not saved changes nothing: %s", async (reason, answer) => {
  const { server, last, dispatch } = await loaded();
  server.next = [answer, answer];
  const problem = { id: JAPAN.id, reason };

  expect(await correctMemory(JAPAN.id, CHANGE, dispatch)).toBe(false);
  expect(last()).toEqual({ ...ready(COFFEE, JAPAN), problem });
  expect(await deleteMemory(JAPAN.id, dispatch)).toBe(false);
  expect(last()).toEqual({ ...ready(COFFEE, JAPAN), problem });

  await correctMemory(JAPAN.id, CHANGE, dispatch);
  expect(last().problem).toBeNull();
});

test.each([401, 403])("a %i when loading is an expired session", async (code) => {
  fakeMemories().next = [status(code)];
  const { last, dispatch } = store();
  await loadMemories(dispatch);
  expect(last().load).toBe("expired");
});
