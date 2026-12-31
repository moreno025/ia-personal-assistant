import { afterEach, expect, test, vi } from "vitest";

import { loadConversation, retryMessage, sendMessage } from "./client";
import {
  type Conversation,
  type ConversationEvent,
  EMPTY_CONVERSATION,
  reduceConversation,
} from "./conversation";
import {
  events,
  exchange,
  fakeApi,
  noConnection,
  openReply,
  status,
  stored,
} from "./fake-api";

afterEach(() => vi.unstubAllGlobals());

const before = exchange("Hola", "Buenas", 0);
const answered = exchange("Compra pan", "Guardado", 1);
const done = events({
  type: "done",
  reply: "Guardado",
  created_at: answered[1].created_at,
  awaits_deletion: false,
  plan: null,
});

function conversation() {
  let state: Conversation = EMPTY_CONVERSATION;
  const dispatch = (event: ConversationEvent) => {
    state = reduceConversation(state, event);
  };
  return {
    get state() {
      return state;
    },
    load: () => loadConversation(dispatch),
    send: (message: string) => sendMessage(message, dispatch),
    retry: () => {
      if (state.turn.status !== "failed") throw new Error("Nothing to retry");
      return retryMessage(state.turn.message, state.lastStored, dispatch);
    },
  };
}

const texts = ({ messages }: Conversation) => messages.map(({ text }) => text);

test("a message is sent and its reply is kept", async () => {
  const api = fakeApi({ messages: [stored()], chat: [done] });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  expect(api.sent).toEqual(["Compra pan"]);
  expect(texts(chat.state)).toEqual(["Compra pan", "Guardado"]);
});

test.each([
  ["the connection fails", noConnection, "lost"],
  ["the reply ends without a final event", events(), "lost"],
  ["the server is not available", status(503), "unavailable"],
])("sending fails when %s", async (_, answer, reason) => {
  fakeApi({ messages: [stored()], chat: [answer] });
  const chat = conversation();
  await chat.load();
  await chat.send("Hola");
  expect(chat.state.turn).toMatchObject({ status: "failed", reason });
});

test("a connection cut in the middle keeps the text received", async () => {
  const reply = openReply();
  fakeApi({ messages: [stored()], chat: [reply.answer] });
  const chat = conversation();
  await chat.load();
  const sending = chat.send("Hola");
  reply.send({ type: "text", text: "Bue" });
  await vi.waitFor(() => expect(chat.state.turn).toMatchObject({ text: "Bue" }));
  reply.cut();
  await sending;
  expect(chat.state.turn).toMatchObject({ reason: "lost", text: "Bue" });
});

test.each([401, 403])("a %i is an expired session", async (code) => {
  fakeApi({ messages: [stored(), status(code)], chat: [status(code)] });
  const chat = conversation();
  await chat.load();
  await chat.send("Hola");
  expect(chat.state.turn).toEqual({ status: "expired" });

  const other = conversation();
  await other.load();
  expect(other.state.turn).toEqual({ status: "expired" });
});

test("retrying shows the reply that was stored, without sending again", async () => {
  const api = fakeApi({
    messages: [stored(...before), stored(...before, ...answered)],
    chat: [noConnection],
  });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  await chat.retry();
  expect(api.sent).toEqual(["Compra pan"]);
  expect(texts(chat.state)).toEqual(["Hola", "Buenas", "Compra pan", "Guardado"]);
  expect(chat.state.turn).toEqual({ status: "idle" });
});

test("retrying sends again a message that was not answered", async () => {
  const api = fakeApi({
    messages: [stored(...before)],
    chat: [noConnection, done],
  });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  await chat.retry();
  expect(api.sent).toEqual(["Compra pan", "Compra pan"]);
  expect(texts(chat.state)).toEqual(["Hola", "Buenas", "Compra pan", "Guardado"]);
});

test("an old message with the same text is not the answer", async () => {
  const api = fakeApi({
    messages: [stored(...exchange("Compra pan", "Ya está", 0))],
    chat: [noConnection, done],
  });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  await chat.retry();
  expect(api.sent).toHaveLength(2);
});

test("a newer reply to another message is not the answer", async () => {
  const api = fakeApi({
    messages: [stored(), stored(...exchange("Otro mensaje", "Vale", 1))],
    chat: [noConnection, done],
  });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  await chat.retry();
  expect(api.sent).toHaveLength(2);
});

test.each([
  ["the server is not available", status(503)],
  ["there is no connection", noConnection],
])("retrying does not send anything when %s", async (_, answer) => {
  const api = fakeApi({ messages: [stored(), answer], chat: [noConnection] });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  await chat.retry();
  expect(api.sent).toHaveLength(1);
  expect(chat.state.turn).toMatchObject({
    status: "failed",
    message: "Compra pan",
    retrying: false,
  });
});

test("a session that ends before retrying returns the message to the field", async () => {
  fakeApi({ messages: [stored(), status(401)], chat: [noConnection] });
  const chat = conversation();
  await chat.load();
  await chat.send("Compra pan");
  await chat.retry();
  expect(chat.state).toMatchObject({
    draft: "Compra pan",
    turn: { status: "expired" },
  });
});
