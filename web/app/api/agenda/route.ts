import type { NextRequest } from "next/server";

import { forwardToApi } from "@/lib/server/api";

export function GET(request: NextRequest) {
  const days = new URLSearchParams();
  for (const name of ["start", "end"]) {
    const day = request.nextUrl.searchParams.get(name);
    if (day !== null) days.set(name, day);
  }
  return forwardToApi(request, days.size ? `/agenda?${days}` : "/agenda");
}
