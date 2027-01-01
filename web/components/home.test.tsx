// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeDialogs, fakeTasks, task, TODAY } from "@/lib/agenda/fake-tasks";
import {
  events,
  exchange,
  fakeApi,
  openReply,
  reviewMessage,
  status,
  stored,
} from "@/lib/chat/fake-api";
import type { Language } from "@/lib/language";
import { fakeBrowser, KEY, removeFakeBrowser } from "@/lib/push/fake-browser";
import { fakeSettings } from "@/lib/settings/fake-settings";
import { textsFor } from "@/lib/texts";

import { Home } from "./home";
import { TextsProvider } from "./texts";

const texts = textsFor("es");

const refresh = vi.fn();

vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh }) }));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

const user = userEvent.setup();
const field = () => screen.getByLabelText<HTMLTextAreaElement>(texts.chat.field);
const press = (name: string) => user.click(screen.getByRole("button", { name }));

beforeEach(() => {
  sessionStorage.clear();
  fakeDialogs();
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  removeFakeBrowser();
});

test("the focus goes to the field when the chat opens, and back when it closes", async () => {
  fakeApi({ messages: [stored()] }, fakeTasks());
  render(<Home theme="pond" version="v1" landscape={null} />);
  await press(texts.chat.open);
  expect(document.activeElement).toBe(field());
  await press(texts.chat.close);
  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: texts.chat.open }),
  );
});

test("closing the chat does not interrupt a reply", async () => {
  const reply = openReply();
  fakeApi({ messages: [stored()], chat: [reply.answer] }, fakeTasks());
  render(<Home theme="pond" version="v1" landscape={null} />);
  await press(texts.chat.open);
  await waitFor(() => expect(screen.queryByText(texts.chat.loading)).toBeNull());
  await user.type(field(), "Hola{Enter}");
  reply.send({ type: "text", text: "Uno" });
  await screen.findByText("Uno");

  await press(texts.chat.close);
  reply.send({ type: "text", text: " y dos" });
  await press(texts.chat.open);
  expect(await screen.findByText("Uno y dos")).toBeDefined();
});

test("the entries are only the chat and the day", () => {
  fakeApi({ messages: [stored()] }, fakeTasks());
  render(<Home theme="pond" version="v1" landscape={null} />);
  expect(screen.getAllByRole("link").map((link) => link.textContent)).toEqual([
    texts.home,
  ]);
  const tabs = screen.getAllByRole("navigation").at(-1)!;
  expect(
    within(tabs).getAllByRole("button").map((button) => button.textContent),
  ).toEqual([texts.tabs.chat, texts.tabs.day]);
});

test("the greeting and the date change with the hour of the device", () => {
  vi.useFakeTimers({ now: new Date(2026, 11, 30, 23, 59) });
  fakeApi({ messages: [stored()] }, fakeTasks());
  render(<Home theme="pond" version="v1" landscape={null} />);
  expect(screen.getByText("miércoles, 30 de diciembre")).toBeDefined();
  act(() => vi.advanceTimersByTime(60_000));
  expect(screen.getByText("jueves, 31 de diciembre")).toBeDefined();
});

async function openHome(...answers: Parameters<typeof fakeApi>) {
  fakeApi(...answers);
  render(<Home theme="pond" version="v1" landscape={null} />);
  await waitFor(() => expect(screen.queryByText(texts.chat.loading)).toBeNull());
}

test("changing the tab does not interrupt a reply", async () => {
  const reply = openReply();
  await openHome({ messages: [stored()], chat: [reply.answer] }, fakeTasks());
  const tab = (name: string) => screen.getByRole("button", { name });
  expect(tab(texts.tabs.chat).getAttribute("aria-current")).toBe("page");
  await user.type(field(), "Hola{Enter}");
  reply.send({ type: "text", text: "Uno" });
  await screen.findByText("Uno");

  await press(texts.tabs.day);
  expect(tab(texts.tabs.day).getAttribute("aria-current")).toBe("page");
  expect(tab(texts.tabs.chat).getAttribute("aria-current")).toBeNull();
  reply.send({ type: "text", text: " y dos" });
  await press(texts.tabs.chat);
  expect(await screen.findByText("Uno y dos")).toBeDefined();
});

const done = events({
  type: "done",
  reply: "Guardado",
  created_at: "2026-12-31T20:00:00Z",
  awaits_deletion: false,
  plan: null,
});

test.each([
  ["finishes", done],
  ["fails", events({ type: "error", code: "unavailable", changes_saved: true })],
  ["is not accepted", status(503)],
])("the day is loaded again when a reply %s", async (_, answer) => {
  const tasks = fakeTasks();
  await openHome({ messages: [stored()], chat: [answer] }, tasks);
  await screen.findByText(texts.agenda.empty);
  tasks.tasks = [task("Comprar pan")];

  await user.type(field(), "Apunta comprar pan{Enter}");

  expect(await screen.findByText("Comprar pan")).toBeDefined();
});

test("a reply that ends keeps what is written in the form", async () => {
  const reply = openReply();
  const tasks = fakeTasks();
  await openHome({ messages: [stored()], chat: [reply.answer] }, tasks);
  await screen.findByText(texts.agenda.empty);
  await user.type(field(), "Hola{Enter}");
  await press(texts.agenda.add);
  const title = screen.getByLabelText<HTMLInputElement>(texts.agenda.form.title);
  await user.type(title, "A medias");

  tasks.tasks = [task("Comprar pan")];
  reply.send({
    type: "done",
    reply: "Guardado",
    created_at: `${TODAY}T20:00:00Z`,
    awaits_deletion: false,
    plan: null,
  });

  await screen.findByText("Comprar pan");
  expect(title.isConnected).toBe(true);
  expect(title.value).toBe("A medias");
});

test("the settings and another language keep the reply and the draft", async () => {
  const reply = openReply();
  fakeApi({ messages: [stored()], chat: [reply.answer] }, fakeTasks());
  fakeSettings();
  const page = (language: Language) => (
    <TextsProvider language={language}>
      <Home theme="pond" version="v1" landscape={null} />
    </TextsProvider>
  );
  const { rerender } = render(page("es"));
  // The server draws the page again with the language of the cookie.
  refresh.mockImplementation(() => rerender(page("en")));
  await waitFor(() => expect(screen.queryByText(texts.chat.loading)).toBeNull());
  await user.type(field(), "Hola{Enter}");
  reply.send({ type: "text", text: "Uno" });
  await screen.findByText("Uno");
  await user.type(field(), "A medias");

  await press(texts.settings.title);
  await press("English");
  const panel = within(screen.getByRole("dialog", { name: "Settings" }));
  await user.click(panel.getByRole("button", { name: "Close" }));
  reply.send({ type: "text", text: " y dos" });

  expect(await screen.findByText("Uno y dos")).toBeDefined();
  const translated = screen.getByLabelText<HTMLTextAreaElement>("Message");
  expect(translated.value).toBe("A medias");
  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: "Settings" }),
  );
});

const evening = exchange("Hola", "Buenas", 0);
const review = reviewMessage("¿Y el banco?", 30);
const comeBack = () =>
  act(async () => void document.dispatchEvent(new Event("visibilitychange")));
const chatState = () =>
  document.querySelector<HTMLElement>("[data-chat]")!.dataset;

test("a review opens the chat without moving the focus", async () => {
  await openHome({ messages: [stored(...evening, review)] }, fakeTasks());
  expect(chatState()).toMatchObject({ chat: "open", tab: "chat" });
  expect(document.activeElement).toBe(document.body);
});

test("a review that was answered leaves the chat closed", async () => {
  const answered = exchange("Mañana", "Hecho", 40);
  await openHome({ messages: [stored(review, ...answered)] }, fakeTasks());
  expect(chatState().chat).toBe("closed");
});

test("a review that arrives later opens the chat, and the tab of the phone", async () => {
  await openHome(
    { messages: [stored(...evening), stored(...evening, review)] },
    fakeTasks(),
  );
  await press(texts.tabs.day);
  const focused = document.activeElement;
  expect(chatState()).toMatchObject({ chat: "closed", tab: "day" });
  await comeBack();
  await waitFor(() =>
    expect(chatState()).toMatchObject({ chat: "open", tab: "chat" }),
  );
  expect(document.activeElement).toBe(focused);
});

test("a closed chat stays closed until another review arrives", async () => {
  let messages = [...evening, review];
  await openHome({ messages: [() => Response.json(messages)] }, fakeTasks());
  expect(chatState().chat).toBe("open");
  await press(texts.chat.close);

  await comeBack();
  expect(chatState().chat).toBe("closed");

  messages = [...messages, reviewMessage("¿Y el informe?", 50)];
  await comeBack();
  await waitFor(() => expect(chatState().chat).toBe("open"));
});

const withNotifications = { permission: "granted", subscribedWith: KEY } as const;

test("opening the app registers the device, and another language does it again", async () => {
  fakeApi({ messages: [stored()] }, fakeTasks());
  const browser = fakeBrowser(withNotifications);
  const page = (language: Language) => (
    <TextsProvider language={language}>
      <Home theme="pond" version="v1" landscape={null} />
    </TextsProvider>
  );
  const { rerender } = render(page("es"));
  await waitFor(() => expect(browser.devices).toMatchObject([{ language: "es" }]));

  rerender(page("en"));
  await waitFor(() => expect(browser.devices).toMatchObject([{ language: "en" }]));
  expect(browser.steps).not.toContain("permission");
});

test("opening the app shows no error if the device cannot be registered", async () => {
  fakeApi({ messages: [stored()] }, fakeTasks());
  const browser = fakeBrowser(withNotifications);
  browser.failures.subscribe = 503;
  render(<Home theme="pond" version="v1" landscape={null} />);
  await waitFor(() => expect(browser.steps).toContain("api subscribe"));
  expect(screen.queryByRole("alert")).toBeNull();
});

/** Open the app with a browser that can receive notifications. */
async function openWithBrowser(...answers: Parameters<typeof fakeApi>) {
  fakeApi(...answers);
  const browser = fakeBrowser();
  render(<Home theme="pond" version="v1" landscape={null} />);
  await waitFor(() => expect(screen.queryByText(texts.chat.loading)).toBeNull());
  return browser;
}

test("pressing a notification reads the review and keeps the unsent text", async () => {
  const browser = await openWithBrowser(
    { messages: [stored(...evening), stored(...evening, review)] },
    fakeTasks(),
  );
  await user.type(field(), "A medias");
  await press(texts.tabs.day);
  expect(chatState()).toMatchObject({ chat: "closed", tab: "day" });

  act(() => void browser.press());

  expect(await screen.findAllByText(review.text)).not.toEqual([]);
  expect(chatState()).toMatchObject({ chat: "open", tab: "chat" });
  expect(field().value).toBe("A medias");
});

test("pressing it opens again the chat that was closed, at its end", async () => {
  const browser = await openWithBrowser(
    { messages: [stored(...evening, review)] },
    fakeTasks(),
  );
  await press(texts.chat.close);
  const list = screen.getByRole("region", { name: texts.chat.title });
  Object.defineProperty(list, "scrollHeight", { value: 1000 });
  list.scrollTop = 0;

  act(() => void browser.press());

  expect(chatState().chat).toBe("open");
  expect(list.scrollTop).toBe(1000);
});

test("pressing it does not interrupt a reply", async () => {
  const reply = openReply();
  const browser = await openWithBrowser(
    {
      messages: [stored(...evening), stored(...evening, review)],
      chat: [reply.answer],
    },
    fakeTasks(),
  );
  await user.type(field(), "Hola{Enter}");
  reply.send({ type: "text", text: "Uno" });
  await screen.findByText("Uno");

  await act(async () => void browser.press());
  reply.send({ type: "text", text: " y dos" });

  expect(await screen.findByText("Uno y dos")).toBeDefined();
  expect(chatState().chat).toBe("open");
});
