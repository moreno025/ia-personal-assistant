import { after, type NextRequest } from "next/server";

import { forwardChange } from "@/lib/server/api";

/**
 * The server also reads the reply to its end. Otherwise, when the browser leaves,
 * the hosting could stop the API before the reply is stored.
 */
export async function POST(request: NextRequest): Promise<Response> {
  const response = await forwardChange(request, "/chat");
  if (!response.ok || !response.body) return response;

  const [forBrowser, forServer] = response.body.tee();
  after(readToEnd(forServer));
  return new Response(forBrowser, response);
}

async function readToEnd(stream: ReadableStream<Uint8Array>): Promise<void> {
  const reader = stream.getReader();
  try {
    while (!(await reader.read()).done);
  } catch (error) {
    console.error("The reply of the API was interrupted:", String(error));
  }
}
