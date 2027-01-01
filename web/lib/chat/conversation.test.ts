import { expect, test } from "vitest";

import {
  asksDeletion,
  asksPlan,
  canSend,
  type Conversation,
  type ConversationEvent,
  EMPTY_CONVERSATION,
  pendingReview,
  reduceConversation,
  type StoredMessage,
} from "./conversation";
import { exchange, PLAN, reviewMessage } from "./fake-api";

const question: StoredMessage[] = [
  {
    role: "user",
    text: "Borra el dentista",
    created_at: "2026-12-30T18:00:00Z",
    awaits_deletion: false,
    plan: null,
    review: false,
  },
  {
    role: "assistant",
    text: "¿Borro el dentista?",
    created_at: "2026-12-30T18:00:02Z",
    awaits_deletion: true,
    plan: null,
    review: false,
  },
];

function after(...events: ConversationEvent[]): Conversation {
  return events.reduce(reduceConversation, EMPTY_CONVERSATION);
}

const ready: ConversationEvent = { type: "loaded", messages: [] };
const send: ConversationEvent = { type: "send", message: "Hola" };
const text = (piece: string): ConversationEvent => ({ type: "text", text: piece });
const done: ConversationEvent = {
  type: "done",
  reply: "Buenas",
  created_at: "2026-12-30T19:00:00Z",
  awaits_deletion: false,
  plan: null,
};
const lost: ConversationEvent = { type: "failed", reason: "lost" };

test("a message that is sent waits for its reply and blocks another one", () => {
  const state = after(ready, send);
  expect(state.turn).toMatchObject({
    status: "replying",
    message: "Hola",
    text: "",
  });
  expect(canSend(state)).toBe(false);
  expect(reduceConversation(state, { type: "send", message: "Otro" })).toBe(state);
});

test("nothing is sent before the stored messages are known", () => {
  expect(canSend(after())).toBe(false);
  expect(canSend(after({ type: "load-failed" }))).toBe(false);
  expect(after(send).turn).toEqual({ status: "idle" });
});

test("the pieces of text are joined, and discarded if they are not the reply", () => {
  expect(after(ready, send, text("Voy "), text("a ver")).turn).toMatchObject({
    text: "Voy a ver",
  });
  expect(
    after(ready, send, text("Voy"), { type: "discard" }, text("Hecho")).turn,
  ).toMatchObject({ status: "replying", text: "Hecho" });
});

test("the end leaves the stored reply, even if a piece was misread", () => {
  const state = after(ready, send, text("Bu"), done);
  expect(state.messages).toEqual([
    { role: "user", text: "Hola" },
    { role: "assistant", text: "Buenas" },
  ]);
  expect(state.lastStored).toBe("2026-12-30T19:00:00Z");
  expect(state.turn).toEqual({ status: "idle" });
});

test("a failure keeps the message and the text received", () => {
  const error: ConversationEvent = {
    type: "error",
    code: "incomplete",
    changes_saved: true,
  };
  expect(after(ready, send, text("Bue"), error).turn).toEqual({
    status: "failed",
    message: "Hola",
    text: "Bue",
    reason: "incomplete",
    changesSaved: true,
    retrying: false,
  });
});

test("a failure without text keeps the message", () => {
  expect(
    after(ready, send, { type: "failed", reason: "unavailable" }).turn,
  ).toMatchObject({ message: "Hola", text: "", changesSaved: false });
});

test("a lost connection may have saved changes", () => {
  expect(after(ready, send, lost).turn).toMatchObject({ changesSaved: true });
});

test("another message can be sent after a failure, which stays visible", () => {
  const state = after(ready, send, text("Bue"), lost, {
    type: "send",
    message: "Otro",
  });
  expect(state.messages).toEqual([
    { role: "user", text: "Hola" },
    { role: "assistant", text: "Bue", incomplete: true },
  ]);
  expect(state.turn).toMatchObject({ status: "replying", message: "Otro" });
});

test("a retry that cannot check the messages keeps the text and can be repeated", () => {
  const retrying = after(ready, send, text("Bue"), lost, { type: "retry" });
  expect(retrying.turn).toMatchObject({ text: "Bue", retrying: true });
  expect(canSend(retrying)).toBe(false);
  expect(reduceConversation(retrying, { type: "retry-failed" }).turn).toMatchObject({
    text: "Bue",
    reason: "unavailable",
    changesSaved: true,
    retrying: false,
  });
});

test("sending again does not forget that changes may have been saved", () => {
  const state = after(
    ready,
    send,
    text("Bue"),
    lost,
    { type: "retry" },
    { type: "resend" },
  );
  expect(state.messages).toEqual([]);
  expect(state.turn).toMatchObject({ status: "replying", message: "Hola", text: "" });
  expect(
    reduceConversation(state, { type: "failed", reason: "unavailable" }).turn,
  ).toMatchObject({ changesSaved: true });
});

test("an expired session returns the message to the field, before the draft", () => {
  const state = after(
    ready,
    send,
    { type: "write", draft: "Y otra cosa" },
    { type: "expired" },
  );
  expect(state.draft).toBe("Hola\n\nY otra cosa");
  expect(state.messages).toEqual([]);
  expect(canSend(state)).toBe(false);
});

test("a session that expires while loading does not touch the draft", () => {
  expect(after({ type: "expired" }).draft).toBeNull();
  expect(after({ type: "write", draft: "Hola" }, { type: "expired" }).draft).toBe(
    "Hola",
  );
});

test("only the last question about a deletion is asked", () => {
  const asked = after({ type: "loaded", messages: question });
  expect(asksDeletion(asked)).toBe(true);
  expect(asksDeletion(reduceConversation(asked, send))).toBe(false);
  expect(asksDeletion([send, lost].reduce(reduceConversation, asked))).toBe(false);
  expect(asksDeletion([send, done].reduce(reduceConversation, asked))).toBe(false);
  expect(
    asksDeletion(after(ready, send, { ...done, awaits_deletion: true })),
  ).toBe(true);
});

test("only the plan of the last reply can be confirmed, and the old one stays", () => {
  const planned = after(ready, send, { ...done, plan: PLAN });
  expect(planned.messages.at(-1)?.plan).toEqual(PLAN);
  expect(asksPlan(planned)).toBe(true);
  expect(asksPlan(reduceConversation(planned, send))).toBe(false);
  expect(asksPlan([send, lost].reduce(reduceConversation, planned))).toBe(false);

  const later = [send, done].reduce(reduceConversation, planned);
  expect(asksPlan(later)).toBe(false);
  expect(later.messages.map(({ plan }) => plan)).toEqual([
    undefined,
    PLAN,
    undefined,
    undefined,
  ]);
});

test("a plan is kept after a reload and when a retry finds its reply", () => {
  const messages = exchange("Organízame mañana", "¿Lo guardo?", 0, false, PLAN);
  expect(asksPlan(after({ type: "loaded", messages }))).toBe(true);
  expect(
    asksPlan(
      after(ready, send, lost, { type: "retry" }, { type: "answered", messages }),
    ),
  ).toBe(true);
});

test("a repeated load does not replace the conversation", () => {
  const state = after(ready, send, done);
  expect(reduceConversation(state, ready)).toBe(state);
  expect(reduceConversation(state, { type: "load-failed" })).toBe(state);
});

const earlier = exchange("Hola", "Buenas", 0);
const withReview = [...earlier, reviewMessage("¿Y el banco?", 30)];
const loaded: ConversationEvent = { type: "loaded", messages: earlier };
const refreshed: ConversationEvent = { type: "refreshed", messages: withReview };

test("new messages are shown and announced, and the draft is kept", () => {
  const state = after({ type: "write", draft: "A medias" }, loaded, refreshed);
  expect(state.messages.map(({ text }) => text)).toEqual([
    "Hola",
    "Buenas",
    "¿Y el banco?",
  ]);
  expect(state.announcement).toBe("¿Y el banco?");
  expect(state.draft).toBe("A medias");
});

test.each<[string, ConversationEvent[]]>([
  ["a reply in progress", [send, text("Bu")]],
  ["a failed message", [send, lost]],
  ["an expired session", [{ type: "expired" }]],
])("%s is not replaced by the messages stored since then", (_, events) => {
  const state = after(loaded, ...events);
  expect(reduceConversation(state, refreshed)).toBe(state);
});

test("messages requested before the last reply do not remove it", () => {
  const state = after(loaded, send, done);
  expect(reduceConversation(state, { type: "refreshed", messages: earlier })).toBe(
    state,
  );
});

test("messages that could not be loaded appear when returning", () => {
  const state = after({ type: "load-failed" }, { type: "refreshed", messages: [] });
  expect(state.history).toBe("ready");
  expect(canSend(state)).toBe(true);
});

test("a review is pending until the user writes", () => {
  const state = after(loaded);
  expect(pendingReview(state)).toBeNull();
  const reviewed = reduceConversation(state, refreshed);
  expect(pendingReview(reviewed)).toBe(withReview.at(-1)!.created_at);
  expect(
    pendingReview([send, done].reduce(reduceConversation, reviewed)),
  ).toBeNull();
});
