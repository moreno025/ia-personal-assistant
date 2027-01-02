import { vi } from "vitest";

import type { Phrase } from "./phrases";

export const phrase = (
  text: string,
  content: Partial<Phrase> = {},
): Phrase => ({
  id: text,
  text,
  author: null,
  work: null,
  english: null,
  ...content,
});

/** Simulate `/api/phrases`. Other requests go to the `fetch` that existed before. */
export function fakePhrases(...initial: Phrase[]) {
  const others = globalThis.fetch;
  const server = {
    phrases: initial,
    /** The phrase of today. */
    today: null as Phrase | null,
    /** Times that the phrase of today was requested. */
    todayLoads: 0,
    /** Changes received, with their identifier. */
    changes: [] as unknown[],
    /** Answers used, one by one, instead of the usual one. */
    next: [] as (() => Response | Promise<Response>)[],
    nextToday: [] as (() => Response | Promise<Response>)[],
  };

  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!path.startsWith("/api/phrases")) return others(path, init);
    if (path === "/api/phrases/today") {
      server.todayLoads += 1;
      const other = server.nextToday.shift();
      return other ? other() : Response.json({ phrase: server.today });
    }
    const id = decodeURIComponent(path.split("/")[3] ?? "");
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    if (init?.method) {
      server.changes.push([init.method, id, body].filter(Boolean));
    }
    const other = server.next.shift();
    if (other) return other();
    if (init?.method === "POST") {
      const added = phrase(body.text, body);
      server.phrases = [added, ...server.phrases];
      return Response.json(added, { status: 201 });
    }
    if (!id) return Response.json({ phrases: server.phrases, limit: 500 });
    const known = server.phrases.find((item) => item.id === id);
    if (!known) return new Response(null, { status: 404 });
    if (init?.method === "DELETE") {
      server.phrases = server.phrases.filter((item) => item !== known);
      return new Response(null, { status: 204 });
    }
    const corrected = { ...known, ...body };
    server.phrases = server.phrases.map((item) =>
      item === known ? corrected : item,
    );
    return Response.json(corrected);
  });
  return server;
}
