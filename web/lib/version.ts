/** Whether the answer of the server names a version other than the one on screen. */
export function isNewVersion(onScreen: string, answer: unknown): boolean {
  if (typeof answer !== "object" || answer === null) return false;
  const { version } = answer as { version?: unknown };
  return typeof version === "string" && version !== "" && version !== onScreen;
}

/** The published version, or null if it is not known. */
export async function askVersion(): Promise<unknown> {
  try {
    const response = await fetch("/api/version", { cache: "no-store" });
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}

export function openNewVersion(): void {
  window.location.reload();
}
