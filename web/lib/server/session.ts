import "server-only";

import { type CookieOptions, createServerClient } from "@supabase/ssr";
import {
  isAuthApiError,
  isAuthRetryableFetchError,
  type SupabaseClient,
} from "@supabase/supabase-js";
import type { NextRequest, NextResponse } from "next/server";

import { readSupabaseConfig } from "./config";

type Active = { status: "active"; accessToken: string };

export type Session = Active | { status: "none" } | { status: "unavailable" };

export type SignIn = Active | { status: "wrong" } | { status: "unavailable" };

type CookieChange = { name: string; value: string; options: CookieOptions };

export type SessionCookies = {
  getAll(): { name: string; value: string }[];
  setAll(changes: CookieChange[]): void;
};

type Auth = SupabaseClient["auth"];

const COOKIE_NAME = "session";
const COOKIE_OPTIONS: CookieOptions = {
  path: "/",
  httpOnly: true,
  sameSite: "lax",
  secure: process.env.NODE_ENV === "production",
};
const DEADLINE_MS = 5000;

/**
 * The library retries for almost 30 seconds, so the deadline covers every attempt.
 * It also closes the session with a 429, which is temporary: it is read as a 503.
 */
async function askSupabase<T>(
  cookies: SessionCookies,
  ask: (auth: Auth) => Promise<T>,
): Promise<T | { status: "unavailable" }> {
  const { supabaseUrl, supabasePublishableKey } = readSupabaseConfig();
  const deadline = new AbortController();
  const client = createServerClient(supabaseUrl, supabasePublishableKey, {
    cookies: {
      getAll: () => cookies.getAll(),
      setAll: (changes) => cookies.setAll(changes),
    },
    cookieOptions: { ...COOKIE_OPTIONS, name: COOKIE_NAME },
    global: {
      fetch: async (input, init) => {
        const response = await fetch(input, {
          ...init,
          signal: deadline.signal,
        });
        return response.status === 429
          ? new Response(null, { status: 503 })
          : response;
      },
    },
  });

  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<{ status: "unavailable" }>((resolve) => {
    timer = setTimeout(() => {
      deadline.abort();
      resolve({ status: "unavailable" });
    }, DEADLINE_MS);
  });
  try {
    return await Promise.race([ask(client.auth), timeout]);
  } finally {
    clearTimeout(timer);
  }
}

function forgetSession(cookies: SessionCookies): void {
  const names = cookies
    .getAll()
    .map(({ name }) => name)
    .filter((name) => name === COOKIE_NAME || name.startsWith(`${COOKIE_NAME}.`));
  if (names.length === 0) return;
  cookies.setAll(
    names.map((name) => ({
      name,
      value: "",
      options: { ...COOKIE_OPTIONS, maxAge: 0 },
    })),
  );
}

/** Read the session, renew it if it is about to expire and check its signature. */
export async function readSession(cookies: SessionCookies): Promise<Session> {
  const session = await askSupabase<Session>(cookies, async (auth) => {
    const { data, error } = await auth.getSession();
    if (isAuthRetryableFetchError(error)) return { status: "unavailable" };
    if (!data.session) return { status: "none" };

    const accessToken = data.session.access_token;
    const claims = await auth.getClaims(accessToken);
    if (isAuthRetryableFetchError(claims.error)) return { status: "unavailable" };
    return claims.data ? { status: "active", accessToken } : { status: "none" };
  });
  if (session.status === "none") forgetSession(cookies);
  return session;
}

export async function signIn(
  cookies: SessionCookies,
  email: string,
  password: string,
): Promise<SignIn> {
  return askSupabase<SignIn>(cookies, async (auth) => {
    const { data, error } = await auth.signInWithPassword({ email, password });
    if (data.session) {
      return { status: "active", accessToken: data.session.access_token };
    }
    const wrong = isAuthApiError(error) && error.code === "invalid_credentials";
    return { status: wrong ? "wrong" : "unavailable" };
  });
}

/** Close the session of this browser, even if Supabase does not respond. */
export async function signOut(cookies: SessionCookies): Promise<void> {
  await askSupabase(cookies, (auth) => auth.signOut({ scope: "local" }));
  forgetSession(cookies);
}

/** Cookies of a request, whose changes are sent later in the response. */
export class RequestCookies implements SessionCookies {
  private readonly changes = new Map<string, CookieChange>();

  constructor(private readonly request: NextRequest) {}

  getAll() {
    return this.request.cookies.getAll();
  }

  setAll(changes: CookieChange[]) {
    for (const change of changes) {
      const { name, value } = change;
      if (value) this.request.cookies.set(name, value);
      else this.request.cookies.delete(name);
      this.changes.set(name, change);
    }
  }

  applyTo<T extends NextResponse>(response: T): T {
    for (const { name, value, options } of this.changes.values()) {
      response.cookies.set(name, value, options);
    }
    if (this.changes.size > 0 && !response.headers.has("Cache-Control")) {
      response.headers.set("Cache-Control", "private, no-store");
    }
    return response;
  }
}
