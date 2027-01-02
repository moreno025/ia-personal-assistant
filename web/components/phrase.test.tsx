// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeDialogs, fakeTasks } from "@/lib/agenda/fake-tasks";
import { fakeApi, stored } from "@/lib/chat/fake-api";
import type { Language } from "@/lib/language";
import { fakePhrases, phrase } from "@/lib/phrases/fake-phrases";
import type { Phrase } from "@/lib/phrases/phrases";
import { fakeSettings } from "@/lib/settings/fake-settings";
import { textsFor } from "@/lib/texts";

import { Home } from "./home";
import { TextsProvider } from "./texts";

vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh: vi.fn() }) }));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

const texts = textsFor("es");
const user = userEvent.setup();

const BOTH = phrase("Una frase", {
  author: "Ana",
  work: "Obra",
  english: { text: "A phrase", author: "Anna", work: "Work" },
});

beforeEach(() => {
  sessionStorage.clear();
  fakeDialogs();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const figure = () => screen.queryByRole("figure");
const comeBack = () =>
  act(async () => void document.dispatchEvent(new Event("visibilitychange")));

const page = (language: Language) => (
  <TextsProvider language={language}>
    <Home theme="pond" version="v1" landscape={null} />
  </TextsProvider>
);

/** Open the app and wait until the phrase was requested. */
async function open(today: Phrase | null, language: Language = "es") {
  fakeApi({ messages: [stored()] }, fakeTasks());
  fakeSettings();
  const server = fakePhrases();
  server.today = today;
  const view = render(page(language));
  await waitFor(() => expect(server.todayLoads).toBe(1));
  await act(async () => {});
  return { server, ...view };
}

test("the phrase has its author and its work, told apart from the text", async () => {
  await open(BOTH);
  expect(figure()?.querySelector("q")?.textContent).toBe("Una frase");
  expect(figure()?.querySelector("figcaption")?.textContent).toBe("Ana, Obra");
  expect(figure()?.querySelector("cite")?.textContent).toBe("Obra");
  expect(figure()?.lang).toBe("es");
});

test("another language shows the other version without another request", async () => {
  const { server, rerender } = await open(BOTH);
  rerender(page("en"));
  expect(figure()?.textContent).toBe("A phraseAnna, Work");
  expect(figure()?.lang).toBe("en");
  expect(server.todayLoads).toBe(1);
});

test("a phrase with one version is the same in English, without a language", async () => {
  await open(phrase("Otra frase"), "en");
  expect(figure()?.textContent).toBe("Otra frase");
  expect(figure()?.hasAttribute("lang")).toBe(false);
  expect(figure()?.querySelector("figcaption")).toBeNull();
});

test.each([
  [{ author: "Ana" }, "Ana"],
  [{ work: "Obra" }, "Obra"],
])("only the author or the work: %o", async (content, caption) => {
  await open(phrase("Otra frase", content));
  expect(figure()?.querySelector("figcaption")?.textContent).toBe(caption);
});

test("without phrases, only the greeting is shown", async () => {
  await open(null);
  expect(figure()).toBeNull();
  expect(screen.getByRole("heading", { level: 1 })).toBeDefined();
});

test.each([503, 401])("a %i shows no error and the day works", async (status) => {
  fakeApi({ messages: [stored()] }, fakeTasks());
  const server = fakePhrases();
  server.nextToday = [() => new Response(null, { status })];
  render(page("es"));
  expect(await screen.findByText(texts.agenda.empty)).toBeDefined();
  expect(server.todayLoads).toBe(1);
  expect(figure()).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("coming back shows the phrase of the new day, and a failure keeps the last", async () => {
  const { server } = await open(BOTH);
  server.today = phrase("La de hoy");
  await comeBack();
  await waitFor(() => expect(figure()?.textContent).toBe("La de hoy"));

  server.nextToday = [() => new Response(null, { status: 503 })];
  await comeBack();
  await waitFor(() => expect(server.todayLoads).toBe(3));
  expect(figure()?.textContent).toBe("La de hoy");
});

test("an old answer does not replace a newer one", async () => {
  const { server } = await open(BOTH);
  let answer!: (response: Response) => void;
  server.nextToday = [() => new Promise((resolve) => (answer = resolve))];
  await comeBack();
  server.today = phrase("La de hoy");
  await comeBack();
  await waitFor(() => expect(figure()?.textContent).toBe("La de hoy"));

  await act(async () => answer(Response.json({ phrase: BOTH })));
  expect(figure()?.textContent).toBe("La de hoy");
});

test("the first phrase appears when the panel closes", async () => {
  const { server } = await open(null);
  await user.click(screen.getByRole("button", { name: texts.settings.title }));
  server.today = phrase("La primera");
  expect(figure()).toBeNull();
  const panel = within(screen.getByRole("dialog"));
  await user.click(panel.getByRole("button", { name: texts.settings.close }));
  await waitFor(() => expect(figure()?.textContent).toBe("La primera"));
});
