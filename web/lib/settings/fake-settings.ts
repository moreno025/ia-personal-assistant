import { vi } from "vitest";

import type { AssistantSettings, SettingsChange } from "./settings";

type Answer = () => Response | Promise<Response>;

/** Simulate `/api/settings`. Other requests go to the `fetch` that existed before. */
export function fakeSettings(initial: Partial<AssistantSettings> = {}) {
  const others = globalThis.fetch;
  const server = {
    settings: {
      language: "es",
      practice: false,
      levels: {},
      casualness: "buddy",
      review_time: "22:30",
      ...initial,
    } as AssistantSettings,
    changes: [] as SettingsChange[],
    /** Answers used, one by one, instead of the usual one. */
    next: [] as Answer[],
  };

  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (path !== "/api/settings") return others(path, init);
    const change = init?.body
      ? (JSON.parse(String(init.body)) as SettingsChange)
      : null;
    if (change) server.changes.push(change);
    const other = server.next.shift();
    if (other) return other();
    if (change) {
      const { level, ...rest } = change;
      const settings = { ...server.settings, ...rest };
      server.settings = {
        ...settings,
        levels: level
          ? { ...settings.levels, [settings.language]: level }
          : settings.levels,
      };
    }
    return Response.json(server.settings);
  });
  return server;
}
