import { afterEach, expect, test, vi } from "vitest";

import type { AgendaEvent } from "./agenda";
import { loadAgenda, sendChange } from "./client";

afterEach(() => vi.unstubAllGlobals());

const AGENDA = { today: "2030-01-15", tasks: [], overdue: [] };
const DELETE = { method: "DELETE", id: "a" } as const;

function answerWith(answer: () => Response) {
  const fetchMock = vi.fn(async (path: string, init?: RequestInit) => {
    void [path, init];
    return answer();
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function load(answer: () => Response, day: string | null = null) {
  const fetchMock = answerWith(answer);
  const events: AgendaEvent[] = [];
  await loadAgenda(day, 7, (event) => events.push(event));
  expect(events[0]).toEqual({ type: "load", number: 7 });
  expect(events).toHaveLength(2);
  return { path: fetchMock.mock.calls[0][0], result: events[1] };
}

test("today is requested without dates, and another day with them", async () => {
  const answer = () => Response.json(AGENDA);
  expect(await load(answer)).toEqual({
    path: "/api/agenda",
    result: { type: "loaded", number: 7, agenda: AGENDA },
  });
  expect((await load(answer, "2030-01-18")).path).toBe(
    "/api/agenda?start=2030-01-18&end=2030-01-18",
  );
});

test.each([401, 403])("a %i while loading is an expired session", async (status) => {
  const { result } = await load(() => new Response(null, { status }));
  expect(result).toEqual({ type: "expired" });
});

test.each([
  () => new Response(null, { status: 503 }),
  () => new Response("not json"),
  () => {
    throw new TypeError("Failed to fetch");
  },
])("tasks that do not arrive are a failed load", async (answer) => {
  const { result } = await load(answer);
  expect(result).toEqual({ type: "load-failed", number: 7 });
});

test("each change is sent to its address", async () => {
  const fetchMock = answerWith(() => Response.json({}));
  await sendChange({ method: "PATCH", id: "a", body: { status: "done" } });
  await sendChange(DELETE);
  expect(fetchMock.mock.calls).toMatchObject([
    ["/api/tasks/a", { method: "PATCH", body: '{"status":"done"}' }],
    ["/api/tasks/a", { method: "DELETE" }],
  ]);
  expect(fetchMock.mock.calls[1][1]).not.toHaveProperty("body");
});

test.each([
  ["saved", () => Response.json({}, { status: 201 })],
  ["saved", () => new Response(null, { status: 204 })],
  ["expired", () => new Response(null, { status: 401 })],
  ["expired", () => new Response(null, { status: 403 })],
  ["gone", () => new Response(null, { status: 404 })],
  ["past_date", () => Response.json({ code: "past_date" }, { status: 422 })],
  ["unavailable", () => Response.json({ code: "other" }, { status: 422 })],
  ["unavailable", () => new Response(null, { status: 422 })],
  ["unavailable", () => new Response(null, { status: 503 })],
  [
    "unavailable",
    () => {
      throw new TypeError("Failed to fetch");
    },
  ],
])("the result of a change is %s", async (result, answer) => {
  answerWith(answer);
  expect(await sendChange(DELETE)).toBe(result);
});
