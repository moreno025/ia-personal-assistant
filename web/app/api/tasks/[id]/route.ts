import type { NextRequest } from "next/server";

import { forwardChange } from "@/lib/server/api";

type Context = { params: Promise<{ id: string }> };

const UUID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/i;

async function changeTask(request: NextRequest, { params }: Context) {
  const { id } = await params;
  // Another text could point to a different endpoint of the API.
  if (!UUID.test(id)) return new Response(null, { status: 404 });
  return forwardChange(request, `/tasks/${id}`);
}

export { changeTask as DELETE, changeTask as PATCH };
