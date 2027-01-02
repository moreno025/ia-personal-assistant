import type { NextRequest } from "next/server";

import { forwardItemChange } from "@/lib/server/api";

type Context = { params: Promise<{ id: string }> };

async function changePhrase(request: NextRequest, { params }: Context) {
  return forwardItemChange(request, "/phrases", (await params).id);
}

export { changePhrase as DELETE, changePhrase as PATCH };
