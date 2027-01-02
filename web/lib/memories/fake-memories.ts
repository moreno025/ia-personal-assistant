import { vi } from "vitest";

import type { Memory } from "./memories";

export const memory = (
  content: string,
  changes: Partial<Memory> = {},
): Memory => ({ id: content, kind: "taste", content, reason: null, ...changes });

/** Simulate `/api/memories`. Other requests go to the `fetch` that existed before. */
export function fakeMemories(...initial: Memory[]) {
  const others = globalThis.fetch;
  const server = {
    memories: initial,
    /** Changes received, with their identifier. */
    changes: [] as unknown[],
    /** Answers used, one by one, instead of the usual one. */
    next: [] as (() => Response | Promise<Response>)[],
  };

  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!path.startsWith("/api/memories")) return others(path, init);
    const id = decodeURIComponent(path.split("/")[3] ?? "");
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    if (id) server.changes.push([init?.method, id, body].filter(Boolean));
    const other = server.next.shift();
    if (other) return other();
    if (!id) return Response.json({ memories: server.memories, limit: 50 });
    const known = server.memories.find((item) => item.id === id);
    if (!known) return new Response(null, { status: 404 });
    if (init?.method === "DELETE") {
      server.memories = server.memories.filter((item) => item !== known);
      return new Response(null, { status: 204 });
    }
    const corrected = { ...known, ...body };
    server.memories = server.memories.map((item) =>
      item === known ? corrected : item,
    );
    return Response.json(corrected);
  });
  return server;
}
