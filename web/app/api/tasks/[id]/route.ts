import type { NextRequest } from "next/server";

import { forwardItemChange } from "@/lib/server/api";

type Context = { params: Promise<{ id: string }> };

async function changeTask(request: NextRequest, { params }: Context) {
  return forwardItemChange(request, "/tasks", (await params).id);
}

export { changeTask as DELETE, changeTask as PATCH };
