import type { NextRequest } from "next/server";

import { forwardToApi } from "@/lib/server/api";

export function GET(request: NextRequest) {
  return forwardToApi(request, "/phrases/today");
}
