import type { NextRequest } from "next/server";

import { forwardItemChange } from "@/lib/server/api";

type Context = { params: Promise<{ id: string }> };

async function changeMemory(request: NextRequest, { params }: Context) {
  return forwardItemChange(request, "/memories", (await params).id);
}

export { changeMemory as DELETE, changeMemory as PATCH };
