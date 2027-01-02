import "server-only";

import { type NextRequest, NextResponse } from "next/server";

import { isRejection } from "@/lib/agenda/agenda";
import { isMemoryRejection } from "@/lib/memories/memories";
import { isPhraseRejection } from "@/lib/phrases/phrases";

import { readApiUrl } from "./config";
import { readSession, RequestCookies, signOut } from "./session";

const HEADERS_DEADLINE_MS = 15_000;
const UUID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/i;

type ApiRequest = { method: string; body?: string };

/** Call the API with the token of the user, or return null if it does not respond. */
export async function callApi(
  path: string,
  accessToken: string,
  { method, body }: ApiRequest = { method: "GET" },
): Promise<Response | null> {
  let apiUrl: string;
  try {
    apiUrl = readApiUrl();
  } catch (error) {
    console.error(String(error));
    return null;
  }

  const deadline = new AbortController();
  // Only until the headers arrive: a reply can take longer to be written.
  const timer = setTimeout(() => deadline.abort(), HEADERS_DEADLINE_MS);
  try {
    return await fetch(`${apiUrl}${path}`, {
      method,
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

  const response = await callApi(path, session.accessToken, {
    method: request.method,
    body,
  });
  if (response?.ok) {
    return answer(
      response.status,
      response.body,
      response.headers.get("Content-Type") ?? undefined,
    );
  }
  const code = response?.status === 422 ? await readRejection(response) : null;
  if (code) return answer(422, JSON.stringify({ code }), "application/json");
  if (!response?.bodyUsed) await response?.body?.cancel();
  if (response?.status === 401 || response?.status === 403) {
    await signOut(cookies);
    return answer(response.status);
  }
  const isKnown = response?.status === 404 || response?.status === 422;
  return answer(isKnown ? response.status : 503);
}

/** Like `forwardToApi`, for what changes something: only the app can request it. */
export async function forwardChange(
  request: NextRequest,
  path: string,
): Promise<Response> {
  if (!comesFromTheApp(request)) return new Response(null, { status: 403 });
  if (request.method === "DELETE") return forwardToApi(request, path);
  if (!isJson(request)) return new Response(null, { status: 415 });
  return forwardToApi(request, path, await request.text());
}

/** Like `forwardChange`, for the element of a list. */
export async function forwardItemChange(
  request: NextRequest,
  path: string,
  id: string,
): Promise<Response> {
  // Another text could point to a different endpoint of the API.
  if (!UUID.test(id)) return new Response(null, { status: 404 });
  return forwardChange(request, `${path}/${id}`);
}

/** Return the code of a rule that the page can explain, and nothing else. */
async function readRejection(response: Response): Promise<string | null> {
  try {
    const { detail } = (await response.json()) as {
      detail?: { code?: unknown };
    };
    const code = detail?.code;
    const isKnown =
      isRejection(code) || isMemoryRejection(code) || isPhraseRejection(code);
    return isKnown ? code : null;
  } catch {
    return null;
  }
}

function comesFromTheApp(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  // Behind a proxy, Host is internal. A page of another site cannot send this header.
  const host =
    request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  return (
    origin !== null && URL.canParse(origin) && new URL(origin).host === host
  );
}

function isJson(request: NextRequest): boolean {
  const type = request.headers.get("content-type")?.split(";")[0].trim();
  return type?.toLowerCase() === "application/json";
}
