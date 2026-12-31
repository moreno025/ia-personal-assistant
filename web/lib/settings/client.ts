import type {
  AssistantSettings,
  SettingsChange,
  SettingsEvent,
} from "./settings";

type Dispatch = (event: SettingsEvent) => void;

export async function loadSettings(dispatch: Dispatch): Promise<void> {
  dispatch({ type: "load" });
  const result = await request({ cache: "no-store" });
  if (result === "expired") dispatch({ type: "expired" });
  else if (result) dispatch({ type: "loaded", settings: result });
  else dispatch({ type: "load-failed" });
}

export async function changeSettings(
  change: SettingsChange,
  dispatch: Dispatch,
): Promise<void> {
  dispatch({ type: "change" });
  const result = await request({
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(change),
  });
  if (result === "expired") dispatch({ type: "expired" });
  else if (result) dispatch({ type: "changed", settings: result });
  else dispatch({ type: "change-failed" });
}

/** Return all the settings, or null if the API does not give them. */
async function request(
  init: RequestInit,
): Promise<AssistantSettings | "expired" | null> {
  try {
    const response = await fetch("/api/settings", init);
    // The server closes the session with both statuses.
    if (response.status === 401 || response.status === 403) return "expired";
    return response.ok ? ((await response.json()) as AssistantSettings) : null;
  } catch {
    return null;
  }
}
