import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { PHRASE_REJECTIONS } from "@/lib/phrases/phrases";
import { cookieOf, fakeSupabase } from "@/lib/server/fake-supabase";

import { DELETE, PATCH } from "./[id]/route";
import { GET, POST } from "./route";
import { GET as GET_TODAY } from "./today/route";

const ID = "10000000-0000-4000-8000-000000000001";
const API = "https://api.example.com";
const ADDRESS = "https://app.example.com/api/phrases";
const BODY = '{"text":"Una frase"}';

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;
let cookie: string;

beforeEach(async () => {
  supabase = await fakeSupabase();
  cookie = cookieOf(await supabase.session(900));
});

afterEach(() => vi.unstubAllGlobals());

const METHODS = ["POST", "PATCH", "DELETE"] as const;

const read = (handler: typeof GET) =>
  handler(new NextRequest(ADDRESS, { headers: { cookie } }));

function change(
  method: (typeof METHODS)[number],
  id = ID,
  headers: Record<string, string> = {},
) {
  const hasBody = method !== "DELETE";
  const request = new NextRequest(ADDRESS, {
    method,
    headers: {
      host: "app.example.com",
      origin: "https://app.example.com",
      cookie,
      ...(hasBody ? { "content-type": "application/json" } : {}),
      ...headers,
    },
    body: hasBody ? BODY : undefined,
  });
  if (method === "POST") return POST(request);
  return { PATCH, DELETE }[method](request, { params: Promise.resolve({ id }) });
}

test("each operation reaches its endpoint", async () => {
  supabase.answer("/phrases", () => Response.json({ phrases: [], limit: 500 }));
  expect(await (await read(GET)).json()).toEqual({ phrases: [], limit: 500 });
  supabase.answer("/phrases", () => Response.json({ phrase: null }));
  expect(await (await read(GET_TODAY)).json()).toEqual({ phrase: null });
  supabase.answer("/phrases", () => Response.json({ id: ID }, { status: 201 }));
  expect((await change("POST")).status).toBe(201);
  supabase.answer("/phrases", () => Response.json({ id: ID }));
  expect(await (await change("PATCH")).json()).toEqual({ id: ID });
  supabase.answer("/phrases", () => new Response(null, { status: 204 }));
  expect((await change("DELETE")).status).toBe(204);

  const calls = supabase.fetchMock.mock.calls
    .filter(([url]) => String(url).startsWith(API))
    .map(([url, init]) => [
      init?.method,
      String(url).slice(API.length),
      init?.body,
    ]);
  expect(calls).toEqual([
    ["GET", "/phrases", undefined],
    ["GET", "/phrases/today", undefined],
    ["POST", "/phrases", BODY],
    ["PATCH", `/phrases/${ID}`, BODY],
    ["DELETE", `/phrases/${ID}`, undefined],
  ]);
});

test.each(PHRASE_REJECTIONS)("the code %s reaches the page", async (code) => {
  supabase.answer("/phrases", () =>
    Response.json({ detail: { code } }, { status: 422 }),
  );
  for (const response of [await change("POST"), await change("PATCH")]) {
    expect(response.status).toBe(422);
    expect(await response.json()).toEqual({ code });
  }
});

test.each([404, 422, 503])("a %i of the API has no details", async (status) => {
  supabase.answer("/phrases", () =>
    Response.json({ detail: "hidden" }, { status }),
  );
  for (const method of METHODS) {
    const response = await change(method);
    expect(response.status).toBe(status);
    expect(await response.text()).toBe("");
  }
});

test.each(["unknown", "today", "../chat", `${ID}/x`, `${ID}?x`, ""])(
  "the identifier %j does not reach the API",
  async (id) => {
    for (const method of ["PATCH", "DELETE"] as const) {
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
