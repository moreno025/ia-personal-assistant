import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { cookieOf, fakeSupabase } from "@/lib/server/fake-supabase";

import { GET, PATCH } from "./route";

const SETTINGS = {
  language: "en",
  practice: true,
  levels: { en: "B1" },
  casualness: "buddy",
  review_time: "22:30",
};

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;
let cookie: string;

beforeEach(async () => {
  supabase = await fakeSupabase();
  cookie = cookieOf(await supabase.session(900));
});

afterEach(() => vi.unstubAllGlobals());

const read = () =>
  GET(
    new NextRequest("https://app.example.com/api/settings", {
      headers: { cookie },
    }),
  );

const change = (origin = "https://app.example.com") =>
  PATCH(
    new NextRequest("https://app.example.com/api/settings", {
      method: "PATCH",
      headers: {
        host: "app.example.com",
        origin,
        cookie,
        "content-type": "application/json",
      },
      body: '{"casualness":"buddy"}',
    }),
  );

test("the settings are read and changed in the API", async () => {
  supabase.answer("/settings", () => Response.json(SETTINGS));

  expect(await (await read()).json()).toEqual(SETTINGS);
  expect(await (await change()).json()).toEqual(SETTINGS);

  const calls = supabase.fetchMock.mock.calls
    .filter(([url]) => String(url) === "https://api.example.com/settings")
    .map(([, init]) => [init?.method, init?.body]);
  expect(calls).toEqual([
    ["GET", undefined],
    ["PATCH", '{"casualness":"buddy"}'],
  ]);
});

test("a change from another site is rejected", async () => {
  expect((await change("https://evil.example.com")).status).toBe(403);
  expect(supabase.calls).toEqual([]);
});

test.each([422, 503])("a %i of the API has no details", async (status) => {
  supabase.answer("/settings", () =>
    Response.json({ detail: "hidden" }, { status }),
  );
  for (const response of [await read(), await change()]) {
    expect(response.status).toBe(status);
    expect(await response.text()).toBe("");
  }
});
