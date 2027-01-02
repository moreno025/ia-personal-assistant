import type { Language } from "@/lib/language";

/** One version of a phrase. */
export type Wording = {
  text: string;
  author: string | null;
  work: string | null;
};

/** A phrase as the user wrote it, with its English version if it has one. */
export type Phrase = Wording & { id: string; english: Wording | null };

/** What the API sends: from newest to oldest, and how many there can be. */
export type PhraseList = { phrases: Phrase[]; limit: number };

export type PhraseChange = Wording & { english?: Wording };

/** Reasons of the API that the page can explain. */
export const PHRASE_REJECTIONS = [
  "blank",
  "too_long",
  "repeated",
  "full",
  "no_english",
] as const;

export type PhraseRejection = (typeof PHRASE_REJECTIONS)[number];

export function isPhraseRejection(code: unknown): code is PhraseRejection {
  return PHRASE_REJECTIONS.some((known) => known === code);
}

/** Why a change was not saved. */
export type Problem = PhraseRejection | "unavailable" | "expired";

/**
 * Choose the version for the language of the interface. Its own language is only
 * known if there are two: the app does not ask for it.
 */
export function versionFor(
  phrase: Phrase,
  language: Language,
): { wording: Wording; lang?: Language } {
  if (!phrase.english) return { wording: phrase };
  return language === "en"
    ? { wording: phrase.english, lang: "en" }
    : { wording: phrase, lang: "es" };
}

export type PhrasesState = {
  load: "loading" | "ready" | "failed" | "expired";
  /** Null until they arrive. */
  list: PhraseList | null;
  saving: boolean;
  /** The phrase whose last change was not saved. Its id is null if it is new. */
  problem: { id: string | null; reason: Problem } | null;
  /** The last change was for a phrase that was already deleted. */
  gone: boolean;
};

export type PhrasesEvent =
  | { type: "load" }
  | { type: "loaded"; list: PhraseList }
  | { type: "load-failed" }
  | { type: "load-expired" }
  | { type: "change" }
  | { type: "added"; phrase: Phrase }
  | { type: "corrected"; phrase: Phrase }
  | { type: "deleted"; id: string }
  | { type: "gone"; id: string }
  | { type: "not-saved"; id: string | null; reason: Problem }
  | { type: "forget-problem" };

export const EMPTY_PHRASES: PhrasesState = {
  load: "loading",
  list: null,
  saving: false,
  problem: null,
  gone: false,
};

export function reducePhrases(
  state: PhrasesState,
  event: PhrasesEvent,
): PhrasesState {
  const settled = { ...state, saving: false, problem: null, gone: false };
  switch (event.type) {
    case "load":
      return EMPTY_PHRASES;
    case "loaded":
      return { ...EMPTY_PHRASES, load: "ready", list: event.list };
    case "load-failed":
      return { ...EMPTY_PHRASES, load: "failed" };
    case "load-expired":
      return { ...EMPTY_PHRASES, load: "expired" };
    case "change":
      return { ...settled, saving: true };
    case "added":
      return withPhrases(settled, (phrases) => [event.phrase, ...phrases]);
    case "corrected":
      return withPhrases(settled, (phrases) =>
        phrases.map((phrase) =>
          phrase.id === event.phrase.id ? event.phrase : phrase,
        ),
      );
    case "deleted":
    case "gone":
      return withPhrases({ ...settled, gone: event.type === "gone" }, (phrases) =>
        phrases.filter((phrase) => phrase.id !== event.id),
      );
    case "not-saved":
      return { ...settled, problem: { id: event.id, reason: event.reason } };
    case "forget-problem":
      return { ...state, problem: null };
  }
}

function withPhrases(
  state: PhrasesState,
  change: (phrases: Phrase[]) => Phrase[],
): PhrasesState {
  const { list } = state;
  return { ...state, list: list && { ...list, phrases: change(list.phrases) } };
}
