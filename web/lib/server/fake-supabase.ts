import { vi } from "vitest";

const encode = (value: unknown) =>
  Buffer.from(JSON.stringify(value)).toString("base64url");

const now = () => Math.floor(Date.now() / 1000);

type Answer = Response | Error | "never";

/** A simulated Supabase Auth, which signs its tokens with a real key. */
export async function fakeSupabase() {
  const keys = await crypto.subtle.generateKey(
    { name: "ECDSA", namedCurve: "P-256" },
    true,
    ["sign", "verify"],
  );
  const kid = crypto.randomUUID();
  const publicKey = await crypto.subtle.exportKey("jwk", keys.publicKey);

  async function token(secondsLeft: number): Promise<string> {
    const unsigned = `${encode({ alg: "ES256", kid, typ: "JWT" })}.${encode({
      sub: "user",
      exp: now() + secondsLeft,
      id: crypto.randomUUID(),
    })}`;
    const signature = await crypto.subtle.sign(
      { name: "ECDSA", hash: "SHA-256" },
      keys.privateKey,
      Buffer.from(unsigned),
    );
    return `${unsigned}.${Buffer.from(signature).toString("base64url")}`;
  }

  async function session(secondsLeft: number, accessToken?: string) {
    return {
      access_token: accessToken ?? (await token(secondsLeft)),
      refresh_token: crypto.randomUUID(),
      token_type: "bearer",
      expires_in: secondsLeft,
      expires_at: now() + secondsLeft,
      user: { id: "user" },
    };
  }

  const answers = new Map<string, () => Answer>();
  const calls: string[] = [];

  /** Choose what Supabase or the API answers when the address contains `part`. */
  function answer(part: string, response: () => Answer) {
    answers.set(part, response);
  }
  answer("/.well-known/jwks.json", () =>
    Response.json({ keys: [{ ...publicKey, kid, alg: "ES256", use: "sig" }] }),
  );
  answer("/logout", () => new Response(null, { status: 204 }));

  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = input instanceof Request ? input.url : String(input);
    calls.push(url);
    const found = [...answers].find(([part]) => url.includes(part));
    if (!found) throw new Error(`Unexpected request: ${url}`);
    const response = found[1]();
    if (response === "never") {
      return new Promise<Response>((_, reject) => {
        init?.signal?.addEventListener("abort", () =>
          reject(new Error("aborted")),
        );
      });
    }
    if (response instanceof Error) throw response;
    return response;
  });
  vi.stubGlobal("fetch", fetchMock);

  return { answer, calls, fetchMock, session };
}

export type FakeSession = Awaited<
  ReturnType<Awaited<ReturnType<typeof fakeSupabase>>["session"]>
>;

export function cookieOf(session: FakeSession): string {
  return `session=base64-${encode(session)}`;
}

/** The session that a `Set-Cookie` header would leave in the browser. */
export function sessionIn(response: Response): FakeSession | "deleted" | null {
  const cookie = response.headers
    .getSetCookie()
    .find((header) => header.startsWith("session="));
  if (!cookie) return null;
  const value = cookie.slice("session=".length, cookie.indexOf(";"));
  if (!value) return "deleted";
  return JSON.parse(
    Buffer.from(value.slice("base64-".length), "base64url").toString(),
  );
}

export const authError = (status: number, code: string) => () =>
  Response.json(
    { code, message: "hidden" },
    { status, headers: { "X-Supabase-Api-Version": "2024-01-01" } },
  );
