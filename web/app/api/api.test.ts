import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  authError,
  cookieOf,
  fakeSupabase,
  sessionIn,
} from "@/lib/server/fake-supabase";

import { POST } from "./chat/route";
import { GET } from "./messages/route";

const API = "https://api.example.com";

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;

beforeEach(async () => {
  supabase = await fakeSupabase();
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function send(cookie?: string, headers: Record<string, string> = {}) {
  return POST(
    new NextRequest("https://app.example.com/api/chat", {
      method: "POST",
      headers: {
        host: "app.example.com",
        origin: "https://app.example.com",
        "content-type": "application/json",
        ...(cookie ? { cookie } : {}),
        ...headers,
      },
      body: '{"message":"Mañana"}',
    }),
  );
}

function read(cookie?: string) {
  return GET(
    new NextRequest("https://app.example.com/api/messages", {
      headers: cookie ? { cookie } : {},
    }),
  );
}

const apiCalls = () =>
  supabase.fetchMock.mock.calls.filter(([url]) => String(url).startsWith(API));

test("the messages are requested with the token of the session", async () => {
  const session = await supabase.session(900);
  supabase.answer("/messages", () => Response.json([{ text: "Hola" }]));

  const response = await read(cookieOf(session));

  expect(response.status).toBe(200);
  expect(await response.json()).toEqual([{ text: "Hola" }]);
  expect(response.headers.get("cache-control")).toContain("no-store");
  expect(apiCalls()).toHaveLength(1);
  expect(apiCalls()[0][1]?.headers).toMatchObject({
    Authorization: `Bearer ${session.access_token}`,
  });
});

test("each piece of the reply arrives before the next one is written", async () => {
  let api!: ReadableStreamDefaultController<Uint8Array>;
  const stream = new ReadableStream<Uint8Array>({
    start: (controller) => {
      api = controller;
    },
  });
  supabase.answer(
    "/chat",
    () =>
      new Response(stream, {
        headers: { "Content-Type": "application/x-ndjson" },
      }),
  );
  const renewed = await supabase.session(900);
  supabase.answer("/token", () => Response.json(renewed));

  const response = await send(cookieOf(await supabase.session(-10)));

  expect(response.status).toBe(200);
  expect(response.headers.get("content-type")).toBe("application/x-ndjson");
  expect(response.headers.get("cache-control")).toBe("no-store, no-transform");
  expect(sessionIn(response)).toMatchObject({
    refresh_token: renewed.refresh_token,
  });
  expect(apiCalls()[0][1]).toMatchObject({
    method: "POST",
    body: '{"message":"Mañana"}',
    headers: { Authorization: `Bearer ${renewed.access_token}` },
  });

  const reader = response.body!.getReader();
  // Cut in the middle of the "ñ": the bytes must not be interpreted.
  for (const piece of [[0x7b, 0xc3], [0xb1, 0x7d, 0x0a]]) {
    api.enqueue(Uint8Array.from(piece));
    expect([...(await reader.read()).value!]).toEqual(piece);
  }
  api.close();
  expect((await reader.read()).done).toBe(true);
});

test("without a session the API is not called", async () => {
  for (const response of [await read(), await send()]) {
    expect(response.status).toBe(401);
    expect(await response.text()).toBe("");
  }
  expect(apiCalls()).toEqual([]);
});

test("a session rejected by Supabase is a 401 and is deleted", async () => {
  supabase.answer("/token", authError(400, "refresh_token_not_found"));
  const response = await read(cookieOf(await supabase.session(-10)));
  expect(response.status).toBe(401);
  expect(sessionIn(response)).toBe("deleted");
});

test("a failure while renewing is a 503 and the session stays", async () => {
  supabase.answer("/token", () => new Error("hidden"));
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const pending = read(cookieOf(await supabase.session(-10)));
  await vi.advanceTimersByTimeAsync(5000);
  const response = await pending;
  expect(response.status).toBe(503);
  expect(sessionIn(response)).toBeNull();
  expect(apiCalls()).toEqual([]);
});

test.each([401, 403])("a %i of the API closes the session", async (status) => {
  supabase.answer("/messages", () => Response.json({ detail: "x" }, { status }));
  const response = await read(cookieOf(await supabase.session(900)));
  expect(response.status).toBe(status);
  expect(await response.text()).toBe("");
  expect(sessionIn(response)).toBe("deleted");
});

test.each([
  [422, () => Response.json({ detail: "hidden" }, { status: 422 })],
  [503, () => Response.json({ detail: "hidden" }, { status: 503 })],
  [503, () => new Response("hidden", { status: 500 })],
  [503, () => new Error("hidden")],
])("another failure of the API is a %i without details", async (status, answer) => {
  supabase.answer("/messages", answer);
  const response = await read(cookieOf(await supabase.session(900)));
  expect(response.status).toBe(status);
  expect(await response.text()).toBe("");
  expect(sessionIn(response)).toBeNull();
});

test("an API that never answers is a 503", async () => {
  supabase.answer("/messages", () => "never");
  const cookie = cookieOf(await supabase.session(900));
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const pending = read(cookie);
  await vi.waitFor(() => expect(apiCalls()).toHaveLength(1));
  await vi.advanceTimersByTimeAsync(15_000);
  expect((await pending).status).toBe(503);
});

test.each([
  ["another site", { origin: "https://evil.example.com" }, 403],
  ["another port", { origin: "https://app.example.com:8443" }, 403],
  ["an unknown origin", { origin: "null" }, 403],
  ["a form", { "content-type": "application/x-www-form-urlencoded" }, 415],
  ["plain text", { "content-type": "text/plain; application/json" }, 415],
])("a message from %s is rejected", async (_, headers, status) => {
  const response = await send(cookieOf(await supabase.session(900)), headers);
  expect(response.status).toBe(status);
  expect(supabase.calls).toEqual([]);
});

test("a message without an origin is rejected", async () => {
  const request = new NextRequest("https://app.example.com/api/chat", {
    method: "POST",
    headers: { host: "app.example.com", "content-type": "application/json" },
    body: "{}",
  });
  expect((await POST(request)).status).toBe(403);
});
