import "server-only";

import { type NextRequest, NextResponse } from "next/server";

import { readConfig } from "./config";
import { readSession, RequestCookies, signOut } from "./session";

const HEADERS_DEADLINE_MS = 15_000;

/** Call the API with the token of the user, or return null if it does not respond. */
export async function callApi(
  path: string,
  accessToken: string,
  body?: string,
): Promise<Response | null> {
  const deadline = new AbortController();
  // Only until the headers arrive: a reply can take longer to be written.
  const timer = setTimeout(() => deadline.abort(), HEADERS_DEADLINE_MS);
  try {
    return await fetch(`${readConfig().apiUrl}${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body,
      cache: "no-store",
      redirect: "error",
      signal: deadline.signal,
    });
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/** Send a request of the browser to the API and return its body as it arrives. */
export async function forwardToApi(
  request: NextRequest,
  path: string,
  body?: string,
): Promise<NextResponse> {
  const cookies = new RequestCookies(request);

  function answer(status: number, content: BodyInit | null = null, type?: string) {
    const headers = new Headers({
      // no-transform prevents a compression that would hold back the text.
      "Cache-Control": "no-store, no-transform",
      "X-Accel-Buffering": "no",
    });
    if (type) headers.set("Content-Type", type);
    return cookies.applyTo(new NextResponse(content, { status, headers }));
  }

  const session = await readSession(cookies);
  if (session.status === "none") return answer(401);
  if (session.status === "unavailable") return answer(503);

  const response = await callApi(path, session.accessToken, body);
  if (response?.ok) {
    return answer(
      200,
      response.body,
      response.headers.get("Content-Type") ?? undefined,
    );
  }
  await response?.body?.cancel();
  if (response?.status === 401 || response?.status === 403) {
    await signOut(cookies);
    return answer(response.status);
  }
  return answer(response?.status === 422 ? 422 : 503);
}
