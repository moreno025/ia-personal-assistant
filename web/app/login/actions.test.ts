import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { authError, fakeSupabase } from "@/lib/server/fake-supabase";

import { type LoginState, signIn, signOut } from "./actions";

const jar = vi.hoisted(() => new Map<string, string>());

vi.mock("next/headers", () => ({
  cookies: async () => ({
    getAll: () => [...jar].map(([name, value]) => ({ name, value })),
    set: (name: string, value: string) =>
      value ? jar.set(name, value) : jar.delete(name),
  }),
}));

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;

beforeEach(async () => {
  jar.clear();
  supabase = await fakeSupabase();
  const session = await supabase.session(900);
  supabase.answer("/token", () => Response.json(session));
  supabase.answer("/messages", () => Response.json([]));
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function enter(email = "ana@example.com", password = "secret") {
  const form = new FormData();
  form.set("email", email);
  form.set("password", password);
  return signIn({ error: null, email: "" } satisfies LoginState, form);
}

const goesTo = (path: string) =>
  expect.objectContaining({ digest: expect.stringContaining(`;${path};`) });

test("correct credentials open the chat with a session", async () => {
  await expect(enter()).rejects.toEqual(goesTo("/"));
  expect(jar.has("session")).toBe(true);
});

test("wrong credentials keep the email and never return the password", async () => {
  supabase.answer("/token", authError(400, "invalid_credentials"));
  expect(await enter()).toEqual({ error: "wrong", email: "ana@example.com" });
  expect(jar.size).toBe(0);
});

test("empty credentials do not call Supabase", async () => {
  expect(await enter(" ", "")).toEqual({ error: "wrong", email: "" });
  expect(supabase.calls).toEqual([]);
});

test.each([
  ["does not connect", () => new Error("hidden")],
  ["fails", () => new Response(null, { status: 500 })],
  ["asks to wait", authError(429, "over_request_rate_limit")],
  ["rejects the key of the app", authError(401, "no_authorization")],
  ["never answers", () => "never" as const],
])("the login is not available when Supabase %s", async (_, answer) => {
  supabase.answer("/token", answer);
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const pending = enter();
  await vi.advanceTimersByTimeAsync(5000);
  expect(await pending).toEqual({
    error: "unavailable",
    email: "ana@example.com",
  });
  expect(jar.size).toBe(0);
});

test("an account that the API rejects is signed out", async () => {
  supabase.answer("/messages", () => new Response(null, { status: 403 }));
  expect(await enter()).toEqual({
    error: "forbidden",
    email: "ana@example.com",
  });
  expect(jar.size).toBe(0);
  expect(supabase.calls.some((url) => url.includes("/logout"))).toBe(true);
});

test("the chat opens even if the API is not available", async () => {
  supabase.answer("/messages", () => new Error("hidden"));
  await expect(enter()).rejects.toEqual(goesTo("/"));
  expect(jar.has("session")).toBe(true);
});

test("signing out only closes the session of this browser", async () => {
  await expect(enter()).rejects.toBeDefined();
  await expect(signOut()).rejects.toEqual(goesTo("/login"));
  expect(jar.size).toBe(0);
  expect(supabase.calls.at(-1)).toContain("/logout?scope=local");
});

test("signing out works when Supabase does not respond", async () => {
  await expect(enter()).rejects.toBeDefined();
  supabase.answer("/logout", () => "never");
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const pending = expect(signOut()).rejects.toEqual(goesTo("/login"));
  await vi.advanceTimersByTimeAsync(5000);
  await pending;
  expect(jar.size).toBe(0);
});
