// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";

import { fakePhrases, phrase } from "@/lib/phrases/fake-phrases";
import type { Phrase } from "@/lib/phrases/phrases";
import { textsFor } from "@/lib/texts";

import { Phrases } from "./phrases";
import { TextsProvider } from "./texts";

const texts = textsFor("es").settings.phrases;
const agenda = textsFor("es").agenda;
const user = userEvent.setup();

const ENGLISH = { text: "A phrase", author: "Ana", work: "Work" };
const BOTH = phrase("Una frase", { author: "Ana", work: "Obra", english: ENGLISH });
const SHORT = phrase("Otra frase");

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const button = (name: string) => screen.getByRole("button", { name });
const press = (name: string) => user.click(button(name));
const correct = (item: Phrase) => texts.actionOn(texts.correct, item.text);
const remove = (item: Phrase) => texts.actionOn(texts.delete, item.text);
const failure = (status: number) => () => new Response(null, { status });
const rejection = (code: string) => () => Response.json({ code }, { status: 422 });
const shown = () =>
  screen.getAllByRole("listitem").map((li) => li.querySelector("p")?.textContent);

type Place = Pick<typeof screen, "getByLabelText">;
const form = (name: string) => within(screen.getByRole("form", { name }));
const field = (place: Place, name: string) =>
  place.getByLabelText<HTMLInputElement>(name);

async function write(place: Place, name: string, text: string) {
  await user.clear(field(place, name));
  if (text) await user.type(field(place, name), text);
}

async function open(...phrases: Phrase[]) {
  const server = fakePhrases(...phrases);
  render(<Phrases />);
  await waitFor(() => expect(screen.queryByText(texts.loading)).toBeNull());
  return server;
}

test("the phrases are in their order with the author, the work and the count", async () => {
  await open(SHORT, BOTH);
  expect(shown()).toEqual(["Otra frase", "Una frase"]);
  expect(screen.getByText("Ana, Obra")).toBeDefined();
  expect(screen.getByText("2 de 500")).toBeDefined();
});

test("without phrases, it says so and one can be added", async () => {
  await open();
  expect(screen.getByText(texts.empty)).toBeDefined();
  expect(screen.getByText("0 de 500")).toBeDefined();
  expect(field(form(texts.add), texts.form.text).value).toBe("");
});

test("an added phrase is the first one and the form is ready for the next", async () => {
  const server = await open(SHORT);
  await write(form(texts.add), texts.form.text, "Nueva frase");
  await write(form(texts.add), texts.form.author, "Blas");
  await press(texts.add);

  expect(await screen.findByText("2 de 500")).toBeDefined();
  expect(shown()).toEqual(["Nueva frase", "Otra frase"]);
  expect(server.changes).toEqual([
    ["POST", { text: "Nueva frase", author: "Blas", work: null }],
  ]);
  const text = field(form(texts.add), texts.form.text);
  expect(text.value).toBe("");
  expect(field(form(texts.add), texts.form.author).value).toBe("");
  expect(document.activeElement).toBe(text);
});

test.each(["blank", "too_long", "repeated", "full"] as const)(
  "a rejected phrase stays in the form with the reason: %s",
  async (code) => {
    const server = await open(SHORT);
    server.next = [rejection(code)];
    await write(form(texts.add), texts.form.text, "Nueva frase");
    await press(texts.add);

    const place = form(texts.add);
    expect(await place.findByText(texts.problems[code])).toBeDefined();
    expect(field(place, texts.form.text).value).toBe("Nueva frase");
    expect(shown()).toEqual(["Otra frase"]);
  },
);

test("a phrase that is not saved without the API stays in the form", async () => {
  const server = await open();
  server.next = [failure(503)];
  await write(form(texts.add), texts.form.text, "Nueva frase");
  await press(texts.add);
  expect(await screen.findByText(texts.problems.unavailable)).toBeDefined();
  expect(field(form(texts.add), texts.form.text).value).toBe("Nueva frase");
  expect(screen.getByText("0 de 500")).toBeDefined();
});

test("both versions are corrected together, each one with its name", async () => {
  const server = await open(SHORT, BOTH);
  await press(correct(BOTH));
  const original = within(
    screen.getByRole("group", { name: texts.form.original }),
  );
  const english = within(screen.getByRole("group", { name: texts.form.english }));
  expect(document.activeElement).toBe(field(original, texts.form.text));
  expect(field(english, texts.form.text).value).toBe("A phrase");

  await write(original, texts.form.work, "");
  await write(english, texts.form.text, "Corrected");
  await press(texts.form.save);

  await waitFor(() => expect(document.activeElement).toBe(button(correct(BOTH))));
  expect(server.changes).toEqual([
    [
      "PATCH",
      BOTH.id,
      {
        text: "Una frase",
        author: "Ana",
        work: null,
        english: { ...ENGLISH, text: "Corrected" },
      },
    ],
  ]);
});

test("a phrase with one version only has its three fields", async () => {
  const server = await open(SHORT);
  await press(correct(SHORT));
  const place = form(correct(SHORT));
  expect(place.queryByRole("group")).toBeNull();
  expect(place.getAllByRole("textbox")).toHaveLength(3);

  await write(place, texts.form.text, "Corregida");
  await press(texts.form.save);
  expect(await screen.findByText("Corregida")).toBeDefined();
  expect(server.changes).toEqual([
    ["PATCH", SHORT.id, { text: "Corregida", author: null, work: null }],
  ]);
});

test("a cancelled correction sends nothing and gives the focus back", async () => {
  const server = await open(SHORT);
  await press(correct(SHORT));
  await write(form(correct(SHORT)), texts.form.text, "Otro texto");
  await press(texts.form.cancel);
  expect(shown()).toEqual(["Otra frase"]);
  expect(server.changes).toEqual([]);
  expect(document.activeElement).toBe(button(correct(SHORT)));
});

test("a rejected correction is explained in its form and not in the other one", async () => {
  const server = await open(SHORT);
  server.next = [rejection("repeated")];
  await press(correct(SHORT));
  await press(texts.form.save);
  const place = form(correct(SHORT));
  expect(await place.findByText(texts.problems.repeated)).toBeDefined();
  expect(screen.getAllByText(texts.problems.repeated)).toHaveLength(1);
});

test("a confirmed deletion removes it and lowers the count", async () => {
  const server = await open(SHORT, BOTH);
  await press(remove(SHORT));
  const question = screen.getByText(texts.confirmDelete(SHORT.text));
  expect(question.textContent).toContain("No se puede deshacer");
  expect(server.changes).toEqual([]);

  await press(agenda.delete);
  expect(await screen.findByText("1 de 500")).toBeDefined();
  expect(shown()).toEqual(["Una frase"]);
  await waitFor(() =>
    expect(document.activeElement?.textContent).toBe(texts.title),
  );
});

test("keeping it changes nothing and gives the focus back", async () => {
  const server = await open(SHORT);
  await press(remove(SHORT));
  await press(agenda.keep);
  expect(server.changes).toEqual([]);
  expect(document.activeElement).toBe(button(remove(SHORT)));
});

test("a phrase deleted in another device disappears and it is told", async () => {
  const server = await open(SHORT, BOTH);
  server.phrases = [BOTH];
  await press(remove(SHORT));
  await press(agenda.delete);
  expect(await screen.findByText(texts.gone)).toBeDefined();
  expect(shown()).toEqual(["Una frase"]);
});

test("without the API, it does not say that there are none, and tries again", async () => {
  const server = fakePhrases(SHORT);
  server.next = [failure(503)];
  render(<Phrases />);
  expect(await screen.findByText(texts.loadFailed)).toBeDefined();
  expect(screen.queryByText(texts.empty)).toBeNull();

  await press(texts.loadAgain);
  expect(await screen.findByText("Otra frase")).toBeDefined();
});

test("a deletion that fails keeps the phrase and says so", async () => {
  const server = await open(SHORT);
  server.next = [failure(503)];
  await press(remove(SHORT));
  await press(agenda.delete);
  expect(await screen.findByText(texts.problems.unavailable)).toBeDefined();
  expect(shown()).toEqual(["Otra frase"]);
});

test("only one change is sent at a time", async () => {
  const server = await open(SHORT);
  let answer!: (response: Response) => void;
  server.next = [() => new Promise((resolve) => (answer = resolve))];
  await write(form(texts.add), texts.form.text, "Nueva");
  await press(texts.add);
  await press(texts.form.saving);
  await press(remove(SHORT));
  answer(Response.json(phrase("Nueva"), { status: 201 }));
  await screen.findByText("2 de 500");
  expect(server.changes).toHaveLength(1);
  expect(screen.queryByText(texts.confirmDelete(SHORT.text))).toBeNull();
});

test("an expired session offers to sign in, when loading and when saving", async () => {
  const server = await open();
  server.next = [failure(401)];
  await write(form(texts.add), texts.form.text, "Nueva");
  await press(texts.add);
  const link = await screen.findByRole("link", { name: texts.signIn });
  expect(link.getAttribute("href")).toBe("/login");
  expect(field(form(texts.add), texts.form.text).value).toBe("Nueva");
  cleanup();

  server.next = [failure(401)];
  render(<Phrases />);
  expect(await screen.findByRole("link", { name: texts.signIn })).toBeDefined();
});

test("in English, each phrase has its version and the texts are translated", async () => {
  const server = fakePhrases(SHORT, BOTH);
  render(
    <TextsProvider language="en">
      <Phrases />
    </TextsProvider>,
  );
  expect(await screen.findByText("2 of 500")).toBeDefined();
  expect(shown()).toEqual(["Otra frase", "A phrase"]);
  expect(screen.getByText("Ana, Work").lang).toBe("en");
  expect(screen.getByText("Otra frase").lang).toBe("");

  server.next = [rejection("full")];
  await press("Add phrase");
  expect(
    await screen.findByText(
      "There are already 500 phrases, which is the maximum. Delete one to add another.",
    ),
  ).toBeDefined();
});
