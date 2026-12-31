import type { NextRequest } from "next/server";

import { forwardChange, forwardToApi } from "@/lib/server/api";

export function GET(request: NextRequest) {
  return forwardToApi(request, "/settings");
}

export function PATCH(request: NextRequest) {
  return forwardChange(request, "/settings");
}
