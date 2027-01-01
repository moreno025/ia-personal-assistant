import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { cookieOf, fakeSupabase } from "@/lib/server/fake-supabase";

import { GET } from "./key/route";
import { POST as subscribe } from "./subscribe/route";
import { POST as sendTest } from "./test/route";
import { POST as unsubscribe } from "./unsubscribe/route";

const APP = "https://app.example.com";
const BODY = '{"endpoint":"https://web.push.apple.com/phone"}';
const CHANGES = [
  ["subscribe", subscribe],
  ["unsubscribe", unsubscribe],
  ["test", sendTest],
] as const;

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;
let cookie: string;

beforeEach(async () => {
  supabase = await fakeSupabase();
  cookie = cookieOf(await supabase.session(900));
});

afterEach(() => vi.unstubAllGlobals());

const readKey = (headers: Record<string, string> = { cookie }) =>
  GET(new NextRequest(`${APP}/api/push/key`, { headers }));

const post = (
  route: (typeof CHANGES)[number][1],
  headers: Record<string, string> = {},
) =>
  route(
    new NextRequest(`${APP}/api/push`, {
      method: "POST",
      headers: {
        host: "app.example.com",
        origin: APP,
        cookie,
        "content-type": "application/json",
        ...headers,
      },
      body: BODY,
    }),
  );

const apiCalls = () =>
  supabase.fetchMock.mock.calls
    .filter(([url]) => String(url).startsWith("https://api.example.com"))
    .map(([url, init]) => [String(url), init?.method, init?.body]);

test("the public key is read from the API", async () => {
  supabase.answer("/push/key", () => Response.json({ public_key: "key" }));

  const response = await readKey();

  expect(response.status).toBe(200);
  expect(await response.json()).toEqual({ public_key: "key" });
});

test.each(CHANGES)("%s reaches its endpoint, with the device in the body", async (name, route) => {
  supabase.answer(`/push/${name}`, () => new Response(null, { status: 204 }));

  const response = await post(route);

  expect(response.status).toBe(204);
  expect(apiCalls()).toEqual([
    [`https://api.example.com/push/${name}`, "POST", BODY],
  ]);
});

test("nothing reaches the API without a session", async () => {
  expect((await readKey({})).status).toBe(401);
  for (const [, route] of CHANGES) {
    expect((await post(route, { cookie: "" })).status).toBe(401);
  }
  expect(apiCalls()).toEqual([]);
});

test.each(CHANGES)("%s is rejected from another site", async (_, route) => {
  const response = await post(route, { origin: "https://evil.example.com" });

  expect(response.status).toBe(403);
  expect(supabase.calls).toEqual([]);
});

test.each(
  CHANGES.flatMap(([name, route]) =>
    [404, 422, 503].map((status) => [name, status, route] as const),
  ),
)("%s keeps a %i of the API, without its details", async (name, status, route) => {
  supabase.answer(`/push/${name}`, () =>
    Response.json({ detail: "hidden" }, { status }),
  );

  const response = await post(route);

  expect(response.status).toBe(status);
  expect(await response.text()).toBe("");
});
