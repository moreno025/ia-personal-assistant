import { type NextRequest, NextResponse } from "next/server";

import { readSession, RequestCookies } from "@/lib/server/session";

export const config = {
  matcher: "/((?!api/|_next/static/|_next/image|favicon.ico|manifest.webmanifest$|sw.js$|icons/).*)",
};

/** Renew the session and choose the screen. The API is the one that protects the data. */
export async function proxy(request: NextRequest): Promise<NextResponse> {
  const cookies = new RequestCookies(request);
  const { status } = await readSession(cookies);

  const inLogin = request.nextUrl.pathname === "/login";
  const destination =
    status === "none" && !inLogin
      ? "/login"
      : status === "active" && inLogin
        ? "/"
        : null;
  // A Server Action is a POST to its page: redirecting it would repeat it in another.
  const isVisit = request.method === "GET" || request.method === "HEAD";

  return cookies.applyTo(
    destination && isVisit
      ? NextResponse.redirect(new URL(destination, request.url))
      : NextResponse.next({ request }),
  );
}
