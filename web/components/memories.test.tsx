// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";

import { fakeMemories, memory } from "@/lib/memories/fake-memories";
import type { Memory } from "@/lib/memories/memories";
import { textsFor } from "@/lib/texts";

import { Memories } from "./memories";
import { TextsProvider } from "./texts";

const texts = textsFor("es").settings.memories;
const agenda = textsFor("es").agenda;
const user = userEvent.setup();

const COFFEE = memory("Le encanta el café");
const JAPAN = memory("Ir a Japón", { kind: "wish", reason: "Por mi abuelo" });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const button = (name: string) => screen.getByRole("button", { name });
const press = (name: string) => user.click(button(name));
const correct = (item: Memory) => texts.actionOn(texts.correct, item.content);
const remove = (item: Memory) => texts.actionOn(texts.delete, item.content);
const field = (name: string) =>
  screen.getByLabelText<HTMLTextAreaElement>(name);
const failure = (status: number) => () => new Response(null, { status });

async function write(name: string, text: string) {
  await user.clear(field(name));
  if (text) await user.type(field(name), text);
}

async function open(...memories: Memory[]) {
  const server = fakeMemories(...memories);
  render(<Memories />);
  await waitFor(() => expect(screen.queryByText(texts.loading)).toBeNull());
  return server;
}

test("the memories are in their groups with their reason and the count", async () => {
  await open(COFFEE, JAPAN, memory("No le gusta el té"));

  const tastes = within(screen.getByRole("region", { name: texts.groups.taste }));
  expect(tastes.getAllByRole("listitem")).toHaveLength(2);
  const wishes = within(screen.getByRole("region", { name: texts.groups.wish }));
  expect(wishes.getByText("Ir a Japón")).toBeDefined();
  expect(wishes.getByText("Motivo: Por mi abuelo")).toBeDefined();
  expect(screen.queryByText(texts.groups.concern)).toBeNull();
  expect(screen.getByText("3 de 50")).toBeDefined();
});

test("without memories, it explains how they are created", async () => {
  await open();
  expect(screen.getByText(texts.empty)).toBeDefined();
  expect(screen.getByText("0 de 50")).toBeDefined();
});

test("a correction changes the text, the reason and the group", async () => {
  const server = await open(COFFEE, JAPAN);
  await press(correct(JAPAN));
  expect(document.activeElement).toBe(field(texts.form.content));

  await write(texts.form.content, "Ya ha ido a Japón");
  await write(texts.form.reason, "");
  await user.selectOptions(screen.getByLabelText(texts.form.kind), "about");
  await press(texts.form.save);

  const facts = await screen.findByRole("region", { name: texts.groups.about });
  expect(within(facts).getByText("Ya ha ido a Japón")).toBeDefined();
  expect(screen.queryByText(texts.groups.wish, { selector: "h4" })).toBeNull();
  expect(server.changes).toEqual([
    [
      "PATCH",
      JAPAN.id,
      { kind: "about", content: "Ya ha ido a Japón", reason: null },
    ],
  ]);
  expect(document.activeElement).toBe(
    button(texts.actionOn(texts.correct, "Ya ha ido a Japón")),
  );
});

test.each(["blank", "too_long", "repeated"] as const)(
  "a rejected correction keeps what was written and explains it: %s",
  async (code) => {
    const server = await open(COFFEE);
    server.next = [() => Response.json({ code }, { status: 422 })];
    await press(correct(COFFEE));
    await write(texts.form.content, "Otro texto");
    await press(texts.form.save);

    expect(await screen.findByText(texts.problems[code])).toBeDefined();
    expect(field(texts.form.content).value).toBe("Otro texto");

    await press(texts.form.cancel);
    expect(screen.getByText(COFFEE.content)).toBeDefined();
    expect(screen.queryByText(texts.problems[code])).toBeNull();
  },
);

test("a cancelled correction sends nothing and gives the focus back", async () => {
  const server = await open(COFFEE);
  await press(correct(COFFEE));
  await write(texts.form.content, "Otro texto");
  await press(texts.form.cancel);

  expect(screen.getByText(COFFEE.content)).toBeDefined();
  expect(server.changes).toEqual([]);
  expect(document.activeElement).toBe(button(correct(COFFEE)));
});

test("a confirmed deletion removes it and lowers the count", async () => {
  const server = await open(COFFEE, JAPAN);
  await press(remove(COFFEE));
  const question = screen.getByText(texts.confirmDelete(COFFEE.content));
  expect(question.textContent).toContain("No se puede deshacer");
  expect(question.textContent).toContain("chat");
  expect(server.changes).toEqual([]);

  await press(agenda.delete);
  expect(await screen.findByText("1 de 50")).toBeDefined();
  expect(screen.queryByText(COFFEE.content)).toBeNull();
  expect(server.memories).toEqual([JAPAN]);
  await waitFor(() =>
    expect(document.activeElement?.textContent).toBe(texts.title),
  );
});

test("keeping it changes nothing and gives the focus back", async () => {
  const server = await open(COFFEE);
  await press(remove(COFFEE));
  await press(agenda.keep);
  expect(server.changes).toEqual([]);
  expect(document.activeElement).toBe(button(remove(COFFEE)));
});

test("a memory deleted in another device disappears and it is told", async () => {
  const server = await open(COFFEE, JAPAN);
  server.memories = [JAPAN];
  await press(remove(COFFEE));
  await press(agenda.delete);
  expect(await screen.findByText(texts.gone)).toBeDefined();
  expect(screen.queryByText(COFFEE.content)).toBeNull();
});

test("without the API, it does not say that there is nothing, and tries again", async () => {
  const server = fakeMemories(COFFEE);
  server.next = [failure(503)];
  render(<Memories />);
  expect(await screen.findByText(texts.loadFailed)).toBeDefined();
  expect(screen.queryByText(texts.empty)).toBeNull();

  await press(texts.loadAgain);
  expect(await screen.findByText(COFFEE.content)).toBeDefined();
});

test("a deletion that fails keeps the memory and says so", async () => {
  const server = await open(COFFEE);
  server.next = [failure(503)];
  await press(remove(COFFEE));
  await press(agenda.delete);
  expect(await screen.findByText(texts.problems.unavailable)).toBeDefined();
  expect(screen.getByText(COFFEE.content)).toBeDefined();
  expect(screen.getByText("1 de 50")).toBeDefined();
});

test("only one change is sent at a time", async () => {
  const server = await open(COFFEE);
  let answer!: (response: Response) => void;
  server.next = [() => new Promise((resolve) => (answer = resolve))];
  await press(correct(COFFEE));
  await press(texts.form.save);
  await press(texts.form.saving);
  answer(Response.json(COFFEE));
  await waitFor(() => expect(button(correct(COFFEE))).toBeDefined());
  expect(server.changes).toHaveLength(1);
});

test("an expired session offers to sign in, when loading and when saving", async () => {
  const server = await open(COFFEE);
  server.next = [failure(401)];
  await press(correct(COFFEE));
  await write(texts.form.content, "Otro texto");
  await press(texts.form.save);
  const link = await screen.findByRole("link", { name: texts.signIn });
  expect(link.getAttribute("href")).toBe("/login");
  expect(field(texts.form.content).value).toBe("Otro texto");
  cleanup();

  server.next = [failure(401)];
  render(<Memories />);
  expect(await screen.findByRole("link", { name: texts.signIn })).toBeDefined();
});

test("the tab and its problems are in English", async () => {
  const server = fakeMemories(JAPAN);
  render(
    <TextsProvider language="en">
      <Memories />
    </TextsProvider>,
  );
  expect(await screen.findByText("1 of 50")).toBeDefined();
  expect(screen.getByText("Reason: Por mi abuelo")).toBeDefined();
  server.next = [() => Response.json({ code: "repeated" }, { status: 422 })];
  await press("Correct: Ir a Japón");
  await press("Save");
  expect(
    await screen.findByText("There is already another memory like this one."),
  ).toBeDefined();
});
