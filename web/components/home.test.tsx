// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeApi, openReply, stored } from "@/lib/chat/fake-api";
import { texts } from "@/lib/texts";

import { Home } from "./home";

vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));

const user = userEvent.setup();
const field = () => screen.getByLabelText<HTMLTextAreaElement>(texts.chat.field);
const press = (name: string) => user.click(screen.getByRole("button", { name }));

beforeEach(() => sessionStorage.clear());

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test("the focus goes to the field when the chat opens, and back when it closes", async () => {
  fakeApi({ messages: [stored()] });
  render(<Home theme="pond" landscape={null} />);
  await press(texts.chat.open);
  expect(document.activeElement).toBe(field());
  await press(texts.chat.close);
  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: texts.chat.open }),
  );
});

test("closing the chat does not interrupt a reply", async () => {
  const reply = openReply();
  fakeApi({ messages: [stored()], chat: [reply.answer] });
  render(<Home theme="pond" landscape={null} />);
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

test("there are no entries for functions that do not exist yet", () => {
  fakeApi({ messages: [stored()] });
  render(<Home theme="pond" landscape={null} />);
  expect(screen.getAllByRole("link").map((link) => link.textContent)).toEqual([
    texts.home,
  ]);
});

test("the greeting and the date change with the hour of the device", () => {
  vi.useFakeTimers({ now: new Date(2026, 11, 30, 23, 59) });
  fakeApi({ messages: [stored()] });
  render(<Home theme="pond" landscape={null} />);
  expect(screen.getByText("miércoles, 30 de diciembre")).toBeDefined();
  act(() => vi.advanceTimersByTime(60_000));
  expect(screen.getByText("jueves, 31 de diciembre")).toBeDefined();
});
