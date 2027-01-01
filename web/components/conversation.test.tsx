// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  events,
  exchange,
  fakeApi,
  noConnection,
  openReply,
  PLAN,
  reviewMessage,
  status,
  stored,
} from "@/lib/chat/fake-api";
import { textsFor } from "@/lib/texts";

import { Conversation } from "./conversation";
import { SignOut } from "./sign-out";

const texts = textsFor("es");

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
    plan: null,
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

const planned = () =>
  stored(...exchange("Organízame mañana", "¿Lo guardo?", 0, false, PLAN));

test("a plan is a card with its day, its hours and its tasks in order", async () => {
  await open({ messages: [planned()] });
  const card = screen.getByRole("group", {
    name: chat.plan.title("miércoles, 13 de enero"),
  });
  expect(within(card).getByText(chat.plan.hours("09:00", "21:00"))).toBeDefined();
  expect(
    within(within(card).getByRole("list"))
      .getAllByRole("listitem")
      .map((item) => [...item.querySelectorAll("span")].at(-1)?.textContent),
  ).toEqual([chat.plan.fixed, chat.plan.proposedDuration("30 min"), "1 h 30 min"]);
  expect(card.textContent).toMatch(/10:00Dentista.*12:00Comprar leche.*18:00Gimnasio/);
});

test.each([
  [chat.plan.confirm, chat.plan.confirmMessage],
  [chat.plan.keep, chat.plan.keepMessage],
])("the button %s answers the plan, which stays without buttons", async (name, message) => {
  const api = await open({ messages: [planned()], chat: [finished("Hecho")] });
  await user.click(button(name));
  await screen.findByText("Hecho", { selector: "li *" });
  expect(api.sent).toEqual([message]);
  expect(screen.getByRole("group")).toBeDefined();
  expect(screen.queryByRole("button", { name: chat.plan.confirm })).toBeNull();
  expect(screen.queryByRole("button", { name: chat.plan.keep })).toBeNull();
  expect(document.activeElement).toBe(
    screen.getByRole("region", { name: chat.title }),
  );
});

test("a new plan is announced, but not the one that was already there", async () => {
  const announced = () =>
    screen.getAllByRole("status").map((region) => region.textContent).join(" ");
  await open({
    messages: [planned()],
    chat: [
      events({
        type: "done",
        reply: "Otro plan",
        created_at: "2026-12-30T20:00:00Z",
        awaits_deletion: false,
        plan: PLAN,
      }),
    ],
  });
  expect(announced()).not.toContain(chat.plan.announcement);
  await send("El gimnasio más tarde");
  await waitFor(() => expect(announced()).toContain(chat.plan.announcement));
  expect(screen.getAllByRole("group")).toHaveLength(2);
  expect(screen.getAllByRole("button", { name: chat.plan.confirm })).toHaveLength(1);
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
    plan: null,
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

const comeBack = () =>
  act(async () => void document.dispatchEvent(new Event("visibilitychange")));
const evening = exchange("Hola", "Buenas", 0);
const night = [...evening, reviewMessage("¿Y el banco?", 30)];

test("returning shows the review and keeps the text that is not sent", async () => {
  await open({ messages: [stored(...evening), stored(...night)] });
  await user.type(field(), "A medias");
  await comeBack();
  await waitFor(() => expect(shown()).toEqual(["Hola", "Buenas", "¿Y el banco?"]));
  expect(field().value).toBe("A medias");
  expect(
    screen.getAllByRole("status").some((s) => s.textContent === "¿Y el banco?"),
  ).toBe(true);
});

test("returning does not interrupt or repeat a reply", async () => {
  const reply = openReply();
  const api = await open({
    messages: [stored(...evening), stored(...night)],
    chat: [reply.answer],
  });
  await send("Compra pan");
  reply.send({ type: "text", text: "Guar" });
  await screen.findByText("Guar");
  await comeBack();
  reply.send({ type: "text", text: "dado" });
  await screen.findByText("Guardado");
  expect(shown()).toEqual(["Hola", "Buenas", "Compra pan", "Guardado"]);
  expect(api.sent).toEqual(["Compra pan"]);
});

test("returning keeps a failed message and its button", async () => {
  const api = await open({
    messages: [stored(...evening), stored(...night)],
    chat: [status(503)],
  });
  await send("Compra pan");
  await screen.findByRole("button", { name: chat.retry });
  await comeBack();
  await waitFor(() =>
    expect(api.calls.filter((path) => path === "/api/messages")).toHaveLength(2),
  );
  expect(shown()).toEqual(["Hola", "Buenas", "Compra pan"]);
  expect(button(chat.retry)).toBeDefined();
});

test.each([noConnection, status(503), status(401)])(
  "messages that cannot be read when returning change nothing",
  async (answer) => {
    const api = await open({ messages: [stored(...evening), answer] });
    await comeBack();
    await waitFor(() => expect(api.calls).toHaveLength(2));
    expect(shown()).toEqual(["Hola", "Buenas"]);
    expect(screen.queryByRole("alert")).toBeNull();
  },
);

test("a hidden page does not read the messages", async () => {
  const api = await open({ messages: [stored(...evening)] });
  const visibility = vi
    .spyOn(document, "visibilityState", "get")
    .mockReturnValue("hidden");
  await comeBack();
  visibility.mockRestore();
  expect(api.calls).toHaveLength(1);
});
