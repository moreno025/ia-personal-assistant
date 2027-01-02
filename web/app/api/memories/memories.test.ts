import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { MEMORY_REJECTIONS } from "@/lib/memories/memories";
import { cookieOf, fakeSupabase } from "@/lib/server/fake-supabase";

import { DELETE, PATCH } from "./[id]/route";
import { GET } from "./route";

const ID = "10000000-0000-4000-8000-000000000001";
const API = "https://api.example.com";
const ADDRESS = "https://app.example.com/api/memories";
const BODY = '{"content":"Le gusta el té"}';

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;
let cookie: string;

beforeEach(async () => {
  supabase = await fakeSupabase();
  cookie = cookieOf(await supabase.session(900));
});

afterEach(() => vi.unstubAllGlobals());

const HANDLERS = { PATCH, DELETE };
const METHODS = ["PATCH", "DELETE"] as const;

const read = () => GET(new NextRequest(ADDRESS, { headers: { cookie } }));

function change(
  method: (typeof METHODS)[number],
  id = ID,
  headers: Record<string, string> = {},
) {
  const request = new NextRequest(ADDRESS, {
    method,
    headers: {
      host: "app.example.com",
      origin: "https://app.example.com",
      cookie,
      ...(method === "PATCH" ? { "content-type": "application/json" } : {}),
      ...headers,
    },
    body: method === "PATCH" ? BODY : undefined,
  });
  return HANDLERS[method](request, { params: Promise.resolve({ id }) });
}

test("reading, correcting and deleting reach their endpoint", async () => {
  supabase.answer("/memories", () => Response.json({ memories: [], limit: 50 }));
  expect(await (await read()).json()).toEqual({ memories: [], limit: 50 });
  supabase.answer("/memories", () => Response.json({ id: ID }));
  expect(await (await change("PATCH")).json()).toEqual({ id: ID });
  supabase.answer("/memories", () => new Response(null, { status: 204 }));
  expect((await change("DELETE")).status).toBe(204);

  const calls = supabase.fetchMock.mock.calls
    .filter(([url]) => String(url).startsWith(API))
    .map(([url, init]) => [
      init?.method,
      String(url).slice(API.length),
      init?.body,
    ]);
  expect(calls).toEqual([
    ["GET", "/memories", undefined],
    ["PATCH", `/memories/${ID}`, BODY],
    ["DELETE", `/memories/${ID}`, undefined],
  ]);
});

test.each(MEMORY_REJECTIONS)("the code %s reaches the page", async (code) => {
  supabase.answer("/memories", () =>
    Response.json({ detail: { code } }, { status: 422 }),
  );
  const response = await change("PATCH");
  expect(response.status).toBe(422);
  expect(await response.json()).toEqual({ code });
});

test.each([404, 422, 503])("a %i of the API has no details", async (status) => {
  supabase.answer("/memories", () =>
    Response.json({ detail: "hidden" }, { status }),
  );
  for (const response of [await change("PATCH"), await change("DELETE")]) {
    expect(response.status).toBe(status);
    expect(await response.text()).toBe("");
  }
});

test.each(["unknown", "../chat", `${ID}/x`, `${ID}?x`, ""])(
  "the identifier %j does not reach the API",
  async (id) => {
    for (const method of METHODS) {
      expect((await change(method, id)).status).toBe(404);
    }
    expect(supabase.calls).toEqual([]);
  },
);

test.each(METHODS)("a %s from another site is rejected", async (method) => {
  const headers = { origin: "https://evil.example.com" };
  expect((await change(method, ID, headers)).status).toBe(403);
  expect(supabase.calls).toEqual([]);
});
