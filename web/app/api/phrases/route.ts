import type { NextRequest } from "next/server";

import { forwardChange, forwardToApi } from "@/lib/server/api";

export function GET(request: NextRequest) {
  return forwardToApi(request, "/phrases");
}

export function POST(request: NextRequest) {
  return forwardChange(request, "/phrases");
}
