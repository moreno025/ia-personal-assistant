import type { NextRequest } from "next/server";

import { forwardToApi } from "@/lib/server/api";

function comesFromTheApp(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  const host = request.headers.get("host");
  return (
    origin !== null && URL.canParse(origin) && new URL(origin).host === host
  );
}

function isJson(request: NextRequest): boolean {
  const type = request.headers.get("content-type")?.split(";")[0].trim();
  return type?.toLowerCase() === "application/json";
}

export async function POST(request: NextRequest) {
  if (!comesFromTheApp(request)) return new Response(null, { status: 403 });
  if (!isJson(request)) return new Response(null, { status: 415 });
  return forwardToApi(request, "/chat", await request.text());
}
