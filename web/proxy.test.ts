import { NextRequest } from "next/server";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  authError,
  cookieOf,
  fakeSupabase,
  sessionIn,
} from "@/lib/server/fake-supabase";

import { config, proxy } from "./proxy";

let supabase: Awaited<ReturnType<typeof fakeSupabase>>;

beforeEach(async () => {
  supabase = await fakeSupabase();
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function visit(path: string, cookie?: string, method = "GET") {
  return new NextRequest(`https://app.example.com${path}`, {
    method,
    headers: cookie ? { cookie } : {},
  });
}

const destination = (response: Response) => response.headers.get("location");

test.each(["/", "/anything"])("without a session, %s leads to the login", async (path) => {
  const response = await proxy(visit(path));
  expect(destination(response)).toBe("https://app.example.com/login");
  expect(supabase.calls).toEqual([]);
});

test.each([
  ["/manifest.webmanifest", false],
  ["/icons/icon-180.png", false],
  ["/sw.js", false],
  ["/sw.js/other", true],
  ["/api/version", false],
  ["/", true],
  ["/login", true],
  ["/iconset", true],
  ["/manifest.webmanifest/other", true],
])("the session is checked in %s: %s", (url, checked) => {
  expect(new RegExp(`^${config.matcher}$`).test(url)).toBe(checked);
});

test("without a session, the login is shown", async () => {
  expect(destination(await proxy(visit("/login")))).toBeNull();
});

test("with a session, the page is shown and nothing is renewed", async () => {
  const cookie = cookieOf(await supabase.session(900));
  const response = await proxy(visit("/", cookie));
  expect(destination(response)).toBeNull();
  expect(sessionIn(response)).toBeNull();
});

test("with a session, the login leads to the chat", async () => {
  const cookie = cookieOf(await supabase.session(900));
  expect(destination(await proxy(visit("/login", cookie)))).toBe(
    "https://app.example.com/",
  );
});

test("a Server Action is not redirected", async () => {
  expect(destination(await proxy(visit("/", undefined, "POST")))).toBeNull();
});

test("an expired token is renewed for the page and for the browser", async () => {
  const renewed = await supabase.session(900);
  supabase.answer("/token", () => Response.json(renewed));

  const response = await proxy(visit("/", cookieOf(await supabase.session(-10))));

  expect(destination(response)).toBeNull();
  expect(sessionIn(response)).toMatchObject({
    access_token: renewed.access_token,
    refresh_token: renewed.refresh_token,
  });
  expect(response.headers.get("x-middleware-request-cookie")).toContain(
    response.cookies.get("session")!.value,
  );
  expect(response.headers.get("cache-control")).toContain("no-store");
  const header = response.headers.getSetCookie().join();
  expect(header).toContain("HttpOnly");
  expect(header).toMatch(/SameSite=lax/i);
});

test("the cookies are Secure in production", async () => {
  vi.stubEnv("NODE_ENV", "production");
  vi.resetModules();
  const { proxy: production } = await import("./proxy");
  const renewed = await supabase.session(900);
  supabase.answer("/token", () => Response.json(renewed));
  const response = await production(
    visit("/", cookieOf(await supabase.session(-10))),
  );
  vi.unstubAllEnvs();
  expect(response.headers.getSetCookie().join()).toContain("Secure");
});

test("a rejected session is deleted and leads to the login", async () => {
  supabase.answer("/token", authError(400, "refresh_token_not_found"));
  const response = await proxy(visit("/", cookieOf(await supabase.session(-10))));
  expect(destination(response)).toBe("https://app.example.com/login");
  expect(sessionIn(response)).toBe("deleted");
});

test("a forged session leads to the login", async () => {
  const real = await supabase.session(900);
  const other = await supabase.session(900);
  const parts = real.access_token.split(".");
  parts[2] = other.access_token.split(".")[2];
  const response = await proxy(
    visit("/", cookieOf(await supabase.session(900, parts.join(".")))),
  );
  expect(destination(response)).toBe("https://app.example.com/login");
  expect(sessionIn(response)).toBe("deleted");
});

test.each(["session=garbage", "session=base64-garbage", "session=base64-e30"])(
  "the damaged cookie %s leads to the login",
  async (cookie) => {
    vi.spyOn(console, "warn").mockImplementation(() => {});
    const response = await proxy(visit("/", cookie));
    expect(destination(response)).toBe("https://app.example.com/login");
    expect(sessionIn(response)).toBe("deleted");
  },
);

test.each([
  ["does not connect", () => new Error("hidden")],
  ["fails", () => new Response(null, { status: 500 })],
  ["asks to wait", authError(429, "over_request_rate_limit")],
  ["never answers", () => "never" as const],
])("the session stays when Supabase %s", async (_, answer) => {
  const cookie = cookieOf(await supabase.session(-10));
  supabase.answer("/token", answer);
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });

  for (const path of ["/", "/login"]) {
    const pending = proxy(visit(path, cookie));
    await vi.advanceTimersByTimeAsync(5000);
    const response = await pending;
    expect(destination(response)).toBeNull();
    expect(sessionIn(response)).toBeNull();
  }
});

test("the session stays when its signature cannot be checked", async () => {
  supabase.answer("/.well-known/jwks.json", () => new Error("hidden"));
  const response = await proxy(visit("/", cookieOf(await supabase.session(900))));
  expect(destination(response)).toBeNull();
  expect(sessionIn(response)).toBeNull();
});
