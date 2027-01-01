import type { NextRequest } from "next/server";

import { forwardChange } from "@/lib/server/api";

export function POST(request: NextRequest) {
  return forwardChange(request, "/push/unsubscribe");
}
