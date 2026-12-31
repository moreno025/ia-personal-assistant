import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { REJECTIONS } from "@/lib/agenda/agenda";
import { cookieOf, fakeSupabase, sessionIn } from "@/lib/server/fake-supabase";

import { GET } from "../agenda/route";
import { DELETE, PATCH } from "./[id]/route";
import { POST } from "./route";

const ID = "10000000-0000-4000-8000-000000000001";
const API = "https://api.example.com";

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;
let cookie: string;

beforeEach(async () => {
  supabase = await fakeSupabase();
  cookie = cookieOf(await supabase.session(900));
});

afterEach(() => vi.unstubAllGlobals());

const HANDLERS = { POST, PATCH, DELETE };

function change(
  method: keyof typeof HANDLERS,
  id = ID,
  headers: Record<string, string> = {},
) {
  const request = new NextRequest("https://app.example.com/api/tasks", {
    method,
    headers: {
      host: "app.example.com",
      origin: "https://app.example.com",
      cookie,
      ...(method === "DELETE" ? {} : { "content-type": "application/json" }),
      ...headers,
    },
    body: method === "DELETE" ? undefined : '{"title":"Pan"}',
  });
  return HANDLERS[method](request, { params: Promise.resolve({ id }) });
}

const apiCalls = () =>
  supabase.fetchMock.mock.calls
    .filter(([url]) => String(url).startsWith(API))
    .map(([url, init]) => [
      init?.method,
      String(url).slice(API.length),
      init?.body,
    ]);

test("each change reaches its endpoint with its status", async () => {
  supabase.answer("/tasks", () => Response.json({ id: ID }, { status: 201 }));
  const created = await change("POST");
  expect(created.status).toBe(201);
  expect(await created.json()).toEqual({ id: ID });

  supabase.answer("/tasks", () => Response.json({ id: ID }));
  expect((await change("PATCH")).status).toBe(200);

  supabase.answer("/tasks", () => new Response(null, { status: 204 }));
  expect((await change("DELETE")).status).toBe(204);

  expect(apiCalls()).toEqual([
    ["POST", "/tasks", '{"title":"Pan"}'],
    ["PATCH", `/tasks/${ID}`, '{"title":"Pan"}'],
    ["DELETE", `/tasks/${ID}`, undefined],
  ]);
});

test("the agenda is requested only with its two days", async () => {
  supabase.answer("/agenda", () => Response.json({ today: "2030-01-15" }));
  const read = (query: string) =>
    GET(
      new NextRequest(`https://app.example.com/api/agenda${query}`, {
        headers: { cookie },
      }),
    );

  expect(await (await read("")).json()).toEqual({ today: "2030-01-15" });
  await read("?start=2030-01-18&end=2030-01-18%26x%3D1&other=1");

  expect(apiCalls().map(([, path]) => path)).toEqual([
    "/agenda",
    "/agenda?start=2030-01-18&end=2030-01-18%26x%3D1",
  ]);
});

test.each(REJECTIONS)("the code %s reaches the page", async (code) => {
  supabase.answer("/tasks", () =>
    Response.json({ detail: { code } }, { status: 422 }),
  );
  const response = await change("PATCH");
  expect(response.status).toBe(422);
  expect(await response.json()).toEqual({ code });
});

test.each([
  { detail: { code: "hidden" } },
  { detail: [{ msg: "hidden" }] },
  { detail: "hidden" },
  {},
])("an unknown reason does not reach the page: %j", async (body) => {
  supabase.answer("/tasks", () => Response.json(body, { status: 422 }));
  const response = await change("PATCH");
  expect(response.status).toBe(422);
  expect(await response.text()).toBe("");
});

test("a task that does not exist is a 404 without details", async () => {
  supabase.answer("/tasks", () =>
    Response.json({ detail: "hidden" }, { status: 404 }),
  );
  const response = await change("DELETE");
  expect(response.status).toBe(404);
  expect(await response.text()).toBe("");
  expect(sessionIn(response)).toBeNull();
});

test.each(["unknown", "../chat", `${ID}/x`, `${ID}?x`, ""])(
  "the identifier %j does not reach the API",
  async (id) => {
    for (const method of ["PATCH", "DELETE"] as const) {
      expect((await change(method, id)).status).toBe(404);
    }
    expect(supabase.calls).toEqual([]);
  },
);

test.each(["POST", "PATCH", "DELETE"] as const)(
  "a %s from another site is rejected",
  async (method) => {
    const headers = { origin: "https://evil.example.com" };
    expect((await change(method, ID, headers)).status).toBe(403);
    expect(supabase.calls).toEqual([]);
  },
);

test.each(["POST", "PATCH"] as const)("a %s of a form is rejected", async (method) => {
  const headers = { "content-type": "text/plain" };
  expect((await change(method, ID, headers)).status).toBe(415);
  expect(supabase.calls).toEqual([]);
});
