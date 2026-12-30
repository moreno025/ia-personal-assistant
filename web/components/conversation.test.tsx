// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  events,
  exchange,
  fakeApi,
  noConnection,
  openReply,
  status,
  stored,
} from "@/lib/chat/fake-api";
import { texts } from "@/lib/texts";

import { Conversation } from "./conversation";
import { SignOut } from "./sign-out";

vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

beforeEach(() => sessionStorage.clear());

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const user = userEvent.setup();
const chat = texts.chat;

const field = () => screen.getByLabelText<HTMLTextAreaElement>(chat.field);
const button = (name: string) => screen.getByRole<HTMLButtonElement>("button", { name });
const shown = () =>
  screen.queryAllByRole("listitem").map((item) => item.querySelector("p")?.textContent);

const finished = (reply: string, awaits_deletion = false) =>
  events({
    type: "done",
    reply,
    created_at: "2026-12-30T20:00:00Z",
    awaits_deletion,
  });

async function open(answers: Parameters<typeof fakeApi>[0]) {
  const api = fakeApi(answers);
  render(<Conversation />);
  await waitFor(() => expect(screen.queryByText(chat.loading)).toBeNull());
  return api;
}

async function send(message: string) {
  await user.type(field(), message);
  await user.click(button(chat.send));
}

test("the stored messages are shown", async () => {
  await open({ messages: [stored(...exchange("Hola", "Buenas", 0))] });
  expect(shown()).toEqual(["Hola", "Buenas"]);
});

test("the first time there is an invitation with an example", async () => {
  await open({ messages: [stored()] });
  expect(screen.getByText(chat.empty)).toBeDefined();
});

test("messages that cannot be loaded can be requested again", async () => {
  await open({
    messages: [status(503), stored(...exchange("Hola", "Buenas", 0))],
  });
  expect(screen.getByRole("alert").textContent).toContain(chat.loadFailed);
  await user.click(button(chat.loadAgain));
  await waitFor(() => expect(shown()).toEqual(["Hola", "Buenas"]));
});

test("a message appears at once, and another can be written but not sent", async () => {
  const reply = openReply();
  const api = await open({ messages: [stored()], chat: [reply.answer] });
  await send("Hola");
  expect(shown()).toEqual(["Hola"]);
  expect(field().value).toBe("");
  expect(screen.getByText(chat.thinking)).toBeDefined();

  await user.type(field(), "Otra cosa{Enter}");
  expect(field().value).toBe("Otra cosa");
  expect(button(chat.send).disabled).toBe(true);
  expect(api.sent).toEqual(["Hola"]);
});

test("Enter sends and Shift+Enter starts another line", async () => {
  const api = await open({ messages: [stored()], chat: [finished("Vale")] });
  await user.type(field(), "Uno{Shift>}{Enter}{/Shift}Dos{Enter}");
  expect(api.sent).toEqual(["Uno\nDos"]);
});

test("a blank message cannot be sent", async () => {
  const api = await open({ messages: [stored()] });
  await user.type(field(), "   {Enter}");
  expect(button(chat.send).disabled).toBe(true);
  expect(api.sent).toEqual([]);
});

test("a message that is too long is not cut or sent", async () => {
  await open({ messages: [stored()] });
  await user.click(field());
  await user.paste("🌸".repeat(4000));
  expect(button(chat.send).disabled).toBe(false);
  await user.paste("a");
  expect(button(chat.send).disabled).toBe(true);
  expect([...field().value]).toHaveLength(4001);
  expect(screen.getByText(chat.tooLong(4001, 4000))).toBeDefined();
});

test("the text is visible while it is written, and thinking returns if discarded", async () => {
  const reply = openReply();
  await open({ messages: [stored()], chat: [reply.answer] });
  await send("Hola");
  reply.send({ type: "text", text: "Voy a ver" });
  await waitFor(() => expect(shown()).toEqual(["Hola", "Voy a ver"]));
  expect(screen.queryByText(chat.thinking)).toBeNull();

  reply.send({ type: "discard" });
  await screen.findByText(chat.thinking);
  expect(shown()).toEqual(["Hola"]);
});

test("a reply that is cut off stays, marked as incomplete, and can be retried", async () => {
  const reply = openReply();
  await open({ messages: [stored()], chat: [reply.answer, finished("Buenas")] });
  await send("Hola");
  reply.send({ type: "text", text: "Bue" });
  await waitFor(() => expect(shown()).toEqual(["Hola", "Bue"]));
  reply.cut();
  await screen.findByText(chat.incomplete);
  expect(shown()).toEqual(["Hola", "Bue"]);
  expect(screen.getByRole("alert").textContent).toBe(
    `${chat.failures.lost} ${chat.changesSaved}`,
  );

  await user.click(button(chat.retry));
  await waitFor(() => expect(shown()).toEqual(["Hola", "Buenas"]));
});

test.each([true, false])(
  "a failure without text tells whether changes were saved: %s",
  async (changes_saved) => {
    await open({
      messages: [stored()],
      chat: [events({ type: "error", code: "unavailable", changes_saved })],
    });
    await send("Hola");
    await screen.findByText(chat.failures.unavailable, { exact: false });
    expect(shown()).toEqual(["Hola"]);
    expect(screen.queryByText(chat.changesSaved, { exact: false }) !== null).toBe(
      changes_saved,
    );
    expect(button(chat.retry)).toBeDefined();
  },
);

test("an expired session offers to sign in and keeps the text for later", async () => {
  await open({ messages: [stored()], chat: [status(401)] });
  await send("Hola");
  const link = await screen.findByRole("link", { name: chat.signIn });
  expect(link.getAttribute("href")).toBe("/login");
  expect(field().value).toBe("Hola");
  expect(button(chat.send).disabled).toBe(true);

  cleanup();
  const api = await open({ messages: [stored()] });
  expect(field().value).toBe("Hola");
  expect(api.sent).toEqual([]);
});

test.each([
  [chat.deletion.confirm, chat.deletion.confirmMessage],
  [chat.deletion.keep, chat.deletion.keepMessage],
])("the button %s sends an ordinary message", async (name, message) => {
  const api = await open({
    messages: [stored(...exchange("Borra el dentista", "¿Lo borro?", 0, true))],
    chat: [finished("Hecho")],
  });
  await user.type(field(), "A medias");
  await user.click(button(name));
  await waitFor(() =>
    expect(shown()).toEqual(["Borra el dentista", "¿Lo borro?", message, "Hecho"]),
  );
  expect(api.sent).toEqual([message]);
  expect(field().value).toBe("A medias");
  expect(screen.queryByRole("button", { name })).toBeNull();
});

test("the text that is not sent survives a reload", async () => {
  await open({ messages: [stored()] });
  await user.type(field(), "A medias");
  cleanup();
  await open({ messages: [stored()] });
  expect(field().value).toBe("A medias");
});

test("a sent message is not kept in the browser", async () => {
  await open({ messages: [stored()], chat: [finished("Buenas")] });
  await send("Hola");
  await waitFor(() => expect(shown()).toEqual(["Hola", "Buenas"]));
  expect(sessionStorage).toHaveLength(0);
});

test("signing out deletes the text that is not sent", async () => {
  await open({ messages: [stored()] });
  await user.type(field(), "A medias");
  expect(sessionStorage).toHaveLength(1);
  render(<SignOut />);
  await user.click(button(texts.signOut));
  expect(sessionStorage).toHaveLength(0);
});

test("the chat follows the reply only if the user is at the end", async () => {
  const reply = openReply();
  await open({ messages: [stored()], chat: [reply.answer] });
  const list = screen.getByRole("region", { name: chat.title });
  let height = 1000;
  Object.defineProperty(list, "scrollHeight", { get: () => height });
  Object.defineProperty(list, "clientHeight", { value: 200 });

  await send("Hola");
  expect(list.scrollTop).toBe(1000);

  height = 1500;
  reply.send({ type: "text", text: "Uno" });
  await within(list).findByText("Uno");
  expect(list.scrollTop).toBe(1500);

  list.scrollTop = 300;
  list.dispatchEvent(new Event("scroll"));
  height = 2000;
  reply.send({ type: "text", text: " y dos" });
  await within(list).findByText("Uno y dos");
  expect(list.scrollTop).toBe(300);
});

test("without a connection the message stays and can be retried", async () => {
  await open({ messages: [stored()], chat: [noConnection] });
  await send("Hola");
  await screen.findByText(chat.failures.lost, { exact: false });
  expect(shown()).toEqual(["Hola"]);
});

test("each reply is announced once, when it finishes", async () => {
  const reply = openReply();
  await open({
    messages: [stored(...exchange("Antes", "Vieja", 0))],
    chat: [reply.answer],
  });
  const announced = () =>
    screen.getAllByRole("status").map((region) => region.textContent).join("");
  expect(announced()).toBe("");

  await send("Hola");
  reply.send({ type: "text", text: "Bue" });
  await waitFor(() => expect(shown()).toContain("Bue"));
  expect(announced()).toBe("");

  reply.send({
    type: "done",
    reply: "Buenas",
    created_at: "2026-12-30T20:00:00Z",
    awaits_deletion: false,
  });
  await waitFor(() => expect(announced()).toBe("Buenas"));
  await user.type(field(), "Otra");
  expect(announced()).toBe("Buenas");
});

test("the focus is not lost when the pressed button disappears", async () => {
  await open({
    messages: [stored(...exchange("Borra el dentista", "¿Lo borro?", 0, true))],
    chat: [finished("Hecho")],
  });
  await user.click(button(chat.deletion.confirm));
  expect(document.activeElement).toBe(
    screen.getByRole("region", { name: chat.title }),
  );
});
