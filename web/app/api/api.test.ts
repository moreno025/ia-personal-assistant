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

const background = vi.hoisted(() => [] as Promise<unknown>[]);

vi.mock("next/server", async (importOriginal) => ({
  ...(await importOriginal<typeof import("next/server")>()),
  after: (task: Promise<unknown>) => background.push(task),
}));

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;

beforeEach(async () => {
  background.length = 0;
  supabase = await fakeSupabase();
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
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

/** A reply of the API that the test writes piece by piece. */
function openStream() {
  let api!: ReadableStreamDefaultController<Uint8Array>;
  const cancelled = vi.fn();
  const stream = new ReadableStream<Uint8Array>({
    start: (controller) => {
      api = controller;
    },
    cancel: cancelled,
  });
  supabase.answer(
    "/chat",
    () =>
      new Response(stream, {
        headers: { "Content-Type": "application/x-ndjson" },
      }),
  );
  return { api, cancelled };
}

test("each piece of the reply arrives before the next one is written", async () => {
  const { api } = openStream();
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

test("the reply is read to its end when the browser leaves", async () => {
  const { api, cancelled } = openStream();
  const response = await send(cookieOf(await supabase.session(900)));
  expect(background).toHaveLength(1);
  const finished = vi.fn();
  void background[0].then(finished);

  api.enqueue(Uint8Array.of(1));
  const reader = response.body!.getReader();
  await reader.read();
  // It ends with the other copy, so waiting for it here would last forever.
  const left = reader.cancel();
  api.enqueue(Uint8Array.of(2));
  await new Promise((resolve) => setTimeout(resolve));
  expect(cancelled).not.toHaveBeenCalled();
  expect(finished).not.toHaveBeenCalled();

  api.close();
  await background[0];
  await left;
});

test("a reply that the API interrupts only fails for the browser", async () => {
  const log = vi.spyOn(console, "error").mockImplementation(() => {});
  const { api } = openStream();
  const response = await send(cookieOf(await supabase.session(900)));
  api.error(new Error("interrupted"));
  await expect(response.text()).rejects.toThrow("interrupted");
  await expect(background[0]).resolves.toBeUndefined();
  expect(log).toHaveBeenCalledOnce();
});

test("nothing is left to read when the API rejects the message", async () => {
  supabase.answer("/chat", () => new Response(null, { status: 503 }));
  const response = await send(cookieOf(await supabase.session(900)));
  expect(response.status).toBe(503);
  expect(background).toEqual([]);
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

test("without the address of the API the answer is a 503 and the log names it", async () => {
  vi.stubEnv("API_URL", undefined);
  const log = vi.spyOn(console, "error").mockImplementation(() => {});
  const response = await send(cookieOf(await supabase.session(900)));
  expect(response.status).toBe(503);
  expect(sessionIn(response)).toBeNull();
  expect(log).toHaveBeenCalledWith(expect.stringContaining("API_URL is missing"));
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

test("behind a proxy, the origin is compared with the public address", async () => {
  supabase.answer("/chat", () => new Response("{}"));
  const cookie = cookieOf(await supabase.session(900));
  const proxied = { host: "localhost:5000", "x-forwarded-host": "app.example.com" };
  expect((await send(cookie, proxied)).status).toBe(200);
  const origin = "https://evil.example.com";
  expect((await send(cookie, { ...proxied, origin })).status).toBe(403);
});

test("a message without an origin is rejected", async () => {
  const request = new NextRequest("https://app.example.com/api/chat", {
    method: "POST",
    headers: { host: "app.example.com", "content-type": "application/json" },
    body: "{}",
  });
  expect((await POST(request)).status).toBe(403);
});
