import { afterEach, expect, test, vi } from "vitest";

import {
  addPhrase,
  correctPhrase,
  deletePhrase,
  loadPhraseOfToday,
  loadPhrases,
} from "./client";
import { fakePhrases, phrase } from "./fake-phrases";
import {
  EMPTY_PHRASES,
  PHRASE_REJECTIONS,
  type PhrasesEvent,
  type PhrasesState,
  reducePhrases,
  versionFor,
} from "./phrases";

afterEach(() => vi.unstubAllGlobals());

const ENGLISH = { text: "A phrase", author: "Ana", work: "Work" };
const BOTH = phrase("Una frase", { author: "Ana", work: "Obra", english: ENGLISH });
const SHORT = phrase("Otra frase");
const CHANGE = { text: "Corregida", author: null, work: "Libro" };

/** Apply every event, as React does, and remember each state. */
function store() {
  const states: PhrasesState[] = [EMPTY_PHRASES];
  return {
    states,
    last: () => states.at(-1)!,
    dispatch: (event: PhrasesEvent) => {
      states.push(reducePhrases(states.at(-1)!, event));
    },
  };
}

async function loaded() {
  const server = fakePhrases(SHORT, BOTH);
  const all = store();
  await loadPhrases(all.dispatch);
  return { server, ...all };
}

const ready = (...phrases: (typeof BOTH)[]) => ({
  load: "ready",
  list: { phrases, limit: 500 },
  saving: false,
  problem: null,
  gone: false,
});

const noConnection = () => {
  throw new TypeError("Failed to fetch");
};
const status = (code: number) => () => new Response(null, { status: code });

test("the phrases are loaded in their order with the limit", async () => {
  const { last } = await loaded();
  expect(last()).toEqual(ready(SHORT, BOTH));
});

test.each([status(503), () => new Response("not json"), noConnection])(
  "phrases that do not arrive are a failed load, not an empty list",
  async (answer) => {
    fakePhrases().next = [answer];
    const { last, dispatch } = store();
    await loadPhrases(dispatch);
    expect(last()).toMatchObject({ load: "failed", list: null });
  },
);

test("a new phrase is the first one, as the API saved it", async () => {
  const { server, states, last, dispatch } = await loaded();
  const saved = phrase("Corregida", { id: "new", work: "Libro" });
  server.next = [() => Response.json(saved, { status: 201 })];

  expect(await addPhrase(CHANGE, dispatch)).toBe(true);

  expect(server.changes).toEqual([["POST", CHANGE]]);
  expect(states.at(-2)).toEqual({ ...ready(SHORT, BOTH), saving: true });
  expect(last()).toEqual(ready(saved, SHORT, BOTH));
});

test("a correction keeps the place of the phrase", async () => {
  const { server, last, dispatch } = await loaded();
  const change = { ...CHANGE, english: { ...ENGLISH, text: "Corrected" } };

  expect(await correctPhrase(BOTH.id, change, dispatch)).toBe(true);

  expect(server.changes).toEqual([["PATCH", BOTH.id, change]]);
  expect(last()).toEqual(ready(SHORT, { ...BOTH, ...change }));
});

test("a deleted phrase disappears", async () => {
  const { server, last, dispatch } = await loaded();
  expect(await deletePhrase(SHORT.id, dispatch)).toBe(true);
  expect(server.changes).toEqual([["DELETE", SHORT.id]]);
  expect(last()).toEqual(ready(BOTH));
});

test("a phrase that was already deleted disappears and it is told", async () => {
  const { server, last, dispatch } = await loaded();
  server.phrases = [];

  expect(await deletePhrase(SHORT.id, dispatch)).toBe(true);
  expect(last()).toEqual({ ...ready(BOTH), gone: true });
  expect(await correctPhrase(BOTH.id, CHANGE, dispatch)).toBe(true);
  expect(last()).toEqual({ ...ready(), gone: true });
});

test.each([
  ...PHRASE_REJECTIONS.map(
    (code) => [code, () => Response.json({ code }, { status: 422 })] as const,
  ),
  ["unavailable", status(422)] as const,
  ["unavailable", status(503)] as const,
  ["unavailable", noConnection] as const,
  ["expired", status(401)] as const,
  ["expired", status(403)] as const,
])("a change that is not saved changes nothing: %s", async (reason, answer) => {
  const { server, last, dispatch } = await loaded();
  server.next = [answer, answer, answer];

  expect(await addPhrase(CHANGE, dispatch)).toBe(false);
  expect(last()).toEqual({
    ...ready(SHORT, BOTH),
    problem: { id: null, reason },
  });
  const problem = { id: BOTH.id, reason };
  expect(await correctPhrase(BOTH.id, CHANGE, dispatch)).toBe(false);
  expect(last()).toEqual({ ...ready(SHORT, BOTH), problem });
  expect(await deletePhrase(BOTH.id, dispatch)).toBe(false);
  expect(last()).toEqual({ ...ready(SHORT, BOTH), problem });

  await correctPhrase(BOTH.id, CHANGE, dispatch);
  expect(last().problem).toBeNull();
});

test("a new phrase that finds no endpoint is not saved", async () => {
  const { server, last, dispatch } = await loaded();
  server.next = [status(404)];
  expect(await addPhrase(CHANGE, dispatch)).toBe(false);
  expect(last().problem).toEqual({ id: null, reason: "unavailable" });
});

test.each([401, 403])("a %i when loading is an expired session", async (code) => {
  fakePhrases().next = [status(code)];
  const { last, dispatch } = store();
  await loadPhrases(dispatch);
  expect(last().load).toBe("expired");
});

test("the phrase of today is told apart from a day without it and a failure", async () => {
  const server = fakePhrases();
  expect(await loadPhraseOfToday()).toBeNull();
  server.today = BOTH;
  expect(await loadPhraseOfToday()).toEqual(BOTH);
  for (const answer of [status(503), status(401), noConnection]) {
    server.nextToday = [answer];
    expect(await loadPhraseOfToday()).toBeUndefined();
  }
});

test("the English version is only for the interface in English", () => {
  expect(versionFor(BOTH, "en")).toEqual({ wording: ENGLISH, lang: "en" });
  expect(versionFor(BOTH, "es")).toEqual({ wording: BOTH, lang: "es" });
});

test.each(["es", "en"] as const)(
  "a phrase with one version is shown as it was written in %s",
  (language) => {
    expect(versionFor(SHORT, language)).toEqual({ wording: SHORT });
  },
);
