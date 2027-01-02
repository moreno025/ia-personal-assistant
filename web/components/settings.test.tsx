// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeDialogs } from "@/lib/agenda/fake-tasks";
import { fakeMemories, memory } from "@/lib/memories/fake-memories";
import { fakePhrases, phrase } from "@/lib/phrases/fake-phrases";
import { fakeSettings } from "@/lib/settings/fake-settings";
import type { AssistantSettings } from "@/lib/settings/settings";
import { textsFor } from "@/lib/texts";

import { Settings } from "./settings";

const refresh = vi.fn();

vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh }) }));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

const all = textsFor("es");
const texts = all.settings;
const assistant = texts.assistant;
const user = userEvent.setup();

const button = (name: string) => screen.getByRole("button", { name });
const press = (name: string) => user.click(button(name));
const isPressed = (name: string) =>
  button(name).getAttribute("aria-pressed") === "true";
const list = (name: string) => screen.queryByLabelText<HTMLSelectElement>(name);
const box = () => screen.queryByRole<HTMLInputElement>("checkbox");

beforeEach(() => {
  refresh.mockClear();
  fakeDialogs();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open(
  settings: Partial<AssistantSettings> = {},
  ...next: ReturnType<typeof fakeSettings>["next"]
) {
  const server = fakeSettings(settings);
  server.next = next;
  render(<Settings theme="pond" />);
  await press(texts.title);
  await waitFor(() => expect(screen.queryByText(assistant.loading)).toBeNull());
  return server;
}

const failure = (status: number) => () => new Response(null, { status });

test("both groups are shown with their values and where they apply", async () => {
  await open({ language: "en", practice: true, levels: { en: "B1" } });

  const app = within(screen.getByRole("region", { name: texts.app.title }));
  expect(app.getByText(texts.app.scope)).toBeDefined();
  expect(isPressed(all.theme.names.pond)).toBe(true);
  expect(isPressed("Español")).toBe(true);

  const other = within(screen.getByRole("region", { name: assistant.title }));
  expect(other.getByText(assistant.scope)).toBeDefined();
  expect(list(assistant.language)?.value).toBe("en");
  expect(box()?.checked).toBe(true);
  expect(list(assistant.level)?.value).toBe("B1");
  expect(isPressed(assistant.tones.buddy)).toBe(true);
  expect(list(assistant.reviewTime)?.value).toBe("22:30");
  expect(other.getByText(assistant.reviewDelay)).toBeDefined();
  expect(button(all.signOut)).toBeDefined();
});

test("it opens and closes with the keyboard and gives the focus back", async () => {
  fakeSettings();
  render(<Settings theme="pond" />);
  await user.tab();
  await user.keyboard("{Enter}");
  expect(screen.getByRole("dialog", { name: texts.title })).toBeDefined();
  expect(document.activeElement).toBe(button(texts.close));

  await user.keyboard("{Enter}");
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(document.activeElement).toBe(button(texts.title));
});

test("the practice is not offered in Spanish", async () => {
  await open({ practice: true, levels: { en: "B1" } });
  expect(box()).toBeNull();
  expect(list(assistant.level)).toBeNull();
});

test("the level appears with the practice, and is saved for that language", async () => {
  const server = await open({ language: "en" });
  expect(list(assistant.level)).toBeNull();

  await user.click(box()!);
  await screen.findByText(assistant.withoutLevel);
  expect(list(assistant.level)?.value).toBe("");

  await user.selectOptions(list(assistant.level)!, "B2");
  await waitFor(() => expect(list(assistant.level)?.value).toBe("B2"));
  expect(screen.queryByText(assistant.withoutLevel)).toBeNull();
  expect(server.changes).toEqual([{ practice: true }, { level: "B2" }]);
});

test("a language without a level asks to choose one", async () => {
  await open({ language: "en", practice: true, levels: { en: "B1" } });
  await user.selectOptions(list(assistant.language)!, "fr");
  await screen.findByText(assistant.withoutLevel);
  expect(list(assistant.level)?.value).toBe("");
});

test("each change is saved at once, and only one at a time", async () => {
  let answer!: (response: Response) => void;
  const server = await open();
  server.next = [() => new Promise((resolve) => (answer = resolve))];

  await press(assistant.tones.formal);
  expect(isPressed(assistant.tones.buddy)).toBe(true);
  await press(assistant.tones.unfiltered);
  answer(Response.json({ ...server.settings, casualness: "formal" }));

  await waitFor(() => expect(isPressed(assistant.tones.formal)).toBe(true));
  expect(server.changes).toEqual([{ casualness: "formal" }]);
});

test("a change that is not saved goes back and says so", async () => {
  const server = await open();
  server.next = [failure(503)];
  await press(assistant.tones.formal);
  await screen.findByText(assistant.notSaved);
  expect(isPressed(assistant.tones.buddy)).toBe(true);
  expect(isPressed(assistant.tones.formal)).toBe(false);
});

test("only the allowed times of the review are offered, and one is saved", async () => {
  const server = await open();
  const times = [...list(assistant.reviewTime)!.options].map(({ value }) => value);
  expect(times).toHaveLength(21);
  expect(times.slice(0, 2)).toEqual(["18:00", "18:15"]);
  expect(times.slice(-2)).toEqual(["22:45", "23:00"]);

  await user.selectOptions(list(assistant.reviewTime)!, "21:00");
  await waitFor(() => expect(list(assistant.reviewTime)?.value).toBe("21:00"));
  expect(server.changes).toEqual([{ review_time: "21:00" }]);

  await press(texts.close);
  await press(texts.title);
  await waitFor(() => expect(list(assistant.reviewTime)?.value).toBe("21:00"));
});

test("a time that is not saved goes back and says so", async () => {
  const server = await open();
  server.next = [failure(503)];
  await user.selectOptions(list(assistant.reviewTime)!, "21:00");
  await screen.findByText(assistant.notSaved);
  expect(list(assistant.reviewTime)?.value).toBe("22:30");
});

test("without the API, the app can be changed and the rest tried again", async () => {
  await open({}, failure(503));
  expect(screen.getByText(assistant.loadFailed)).toBeDefined();

  await press(all.theme.names.snow);
  expect(document.documentElement.dataset.theme).toBe("snow");
  expect(isPressed(all.theme.names.snow)).toBe(true);

  await press(assistant.loadAgain);
  await waitFor(() => expect(isPressed(assistant.tones.buddy)).toBe(true));
});

test("an expired session offers to sign in", async () => {
  const server = await open();
  server.next = [failure(401)];
  await press(assistant.tones.formal);
  const link = await screen.findByRole("link", { name: assistant.signIn });
  expect(link.getAttribute("href")).toBe("/login");
});

test("opening it again reads the values and keeps the chosen theme", async () => {
  const server = await open();
  await press(all.theme.names.snow);
  await press(texts.close);
  server.settings = { ...server.settings, language: "en" };

  await press(texts.title);
  await waitFor(() => expect(list(assistant.language)?.value).toBe("en"));
  expect(isPressed(all.theme.names.snow)).toBe(true);
});

test("the language of the app is remembered and the page is drawn again", async () => {
  const server = await open();
  await press("English");
  expect(document.cookie).toContain("language=en");
  expect(refresh).toHaveBeenCalledOnce();
  expect(server.changes).toEqual([]);
});

const tab = (name: string) => screen.getByRole("tab", { name });
const isSelected = (name: string) =>
  tab(name).getAttribute("aria-selected") === "true";

test("the other tab replaces the settings, which are first when opening again", async () => {
  fakeMemories(memory("Le encanta el café"));
  await open();
  expect(isSelected(texts.tabs.preferences)).toBe(true);

  await user.click(tab(texts.tabs.memories));
  expect(await screen.findByText("Le encanta el café")).toBeDefined();
  expect(isSelected(texts.tabs.memories)).toBe(true);
  expect(isSelected(texts.tabs.preferences)).toBe(false);
  expect(screen.queryByText(assistant.title)).toBeNull();
  expect(screen.getByRole("tabpanel", { name: texts.tabs.memories })).toBeDefined();
  expect(screen.getByRole("dialog", { name: texts.title })).toBeDefined();

  await press(texts.close);
  await press(texts.title);
  expect(isSelected(texts.tabs.preferences)).toBe(true);
  await waitFor(() => expect(isPressed(assistant.tones.buddy)).toBe(true));
});

test("the tab of the phrases replaces the one of the memories", async () => {
  fakeMemories(memory("Le encanta el café"));
  fakePhrases(phrase("Una frase"));
  await open();
  await user.click(tab(texts.tabs.memories));
  await screen.findByText("Le encanta el café");
  await user.click(tab(texts.tabs.phrases));
  expect(await screen.findByText("Una frase")).toBeDefined();
  expect(screen.queryByText("Le encanta el café")).toBeNull();
  expect(screen.getByRole("tabpanel", { name: texts.tabs.phrases })).toBeDefined();
});

test("the arrows change the tab, and only the selected one is in the tab order", async () => {
  fakeMemories();
  fakePhrases();
  await open();
  await user.tab();
  expect(document.activeElement).toBe(tab(texts.tabs.preferences));

  for (const [key, name] of [
    ["ArrowRight", texts.tabs.memories],
    ["ArrowRight", texts.tabs.phrases],
    ["ArrowRight", texts.tabs.preferences],
    ["ArrowLeft", texts.tabs.phrases],
    ["ArrowLeft", texts.tabs.memories],
  ]) {
    await user.keyboard(`{${key}}`);
    expect(isSelected(name)).toBe(true);
    expect(document.activeElement).toBe(tab(name));
  }
  expect(tab(texts.tabs.preferences).tabIndex).toBe(-1);

  await user.tab({ shift: true });
  expect(document.activeElement).toBe(button(texts.close));
});

test.each(Object.values(texts.tabs))(
  "Escape closes the panel from the tab %s",
  async (name) => {
    fakeMemories();
    fakePhrases();
    await open();
    await user.click(tab(name));
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(button(texts.title));
  },
);

test("the theme that was chosen is kept after changing the tab", async () => {
  fakeMemories();
  await open();
  await press(all.theme.names.snow);
  await user.click(tab(texts.tabs.memories));
  await user.click(tab(texts.tabs.preferences));
  expect(isPressed(all.theme.names.snow)).toBe(true);
});
