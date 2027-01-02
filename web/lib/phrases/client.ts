import {
  isPhraseRejection,
  type Phrase,
  type PhraseChange,
  type PhraseList,
  type PhrasesEvent,
  type Problem,
  type Wording,
} from "./phrases";

type Dispatch = (event: PhrasesEvent) => void;

/** Return the phrase of today, null if there is none, or undefined if it fails. */
export async function loadPhraseOfToday(): Promise<Phrase | null | undefined> {
  try {
    const response = await fetch("/api/phrases/today", { cache: "no-store" });
    if (!response.ok) return undefined;
    return ((await response.json()) as { phrase: Phrase | null }).phrase;
  } catch {
    return undefined;
  }
}

export async function loadPhrases(dispatch: Dispatch): Promise<void> {
  dispatch({ type: "load" });
  try {
    const response = await fetch("/api/phrases", { cache: "no-store" });
    if (isExpired(response)) return dispatch({ type: "load-expired" });
    if (response.ok) {
      const list = (await response.json()) as PhraseList;
      return dispatch({ type: "loaded", list });
    }
  } catch {
    // The same as an API that is not available.
  }
  dispatch({ type: "load-failed" });
}

/** Return whether it was saved. */
export async function addPhrase(
  phrase: Wording,
  dispatch: Dispatch,
): Promise<boolean> {
  return send(null, dispatch, withBody("POST", phrase));
}

/** Return whether the form can be closed: saved, or there is nothing to correct. */
export async function correctPhrase(
  id: string,
  change: PhraseChange,
  dispatch: Dispatch,
): Promise<boolean> {
  return send(id, dispatch, withBody("PATCH", change));
}

/** Return whether the phrase does not exist anymore. */
export async function deletePhrase(
  id: string,
  dispatch: Dispatch,
): Promise<boolean> {
  return send(id, dispatch, { method: "DELETE" });
}

const withBody = (method: string, body: object): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

/** Send a change. The id is null for a new phrase. */
async function send(
  id: string | null,
  dispatch: Dispatch,
  init: RequestInit,
): Promise<boolean> {
  dispatch({ type: "change" });
  let reason: Problem = "unavailable";
  try {
    const response = await fetch(
      id === null ? "/api/phrases" : `/api/phrases/${id}`,
      init,
    );
    if (response.ok) {
      if (id !== null && init.method === "DELETE") {
        dispatch({ type: "deleted", id });
      } else {
        const phrase = (await response.json()) as Phrase;
        dispatch({ type: id === null ? "added" : "corrected", phrase });
      }
      return true;
    }
    if (response.status === 404 && id !== null) {
      dispatch({ type: "gone", id });
      return true;
    }
    if (isExpired(response)) reason = "expired";
    if (response.status === 422) {
      const { code } = (await response.json()) as { code?: unknown };
      if (isPhraseRejection(code)) reason = code;
    }
  } catch {
    // Nobody knows whether it was saved. Trying again cannot save it twice.
  }
  dispatch({ type: "not-saved", id, reason });
  return false;
}

// The server closes the session with both statuses.
function isExpired(response: Response): boolean {
  return response.status === 401 || response.status === 403;
}
