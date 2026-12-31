// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeDialogs, fakeTasks, task } from "@/lib/agenda/fake-tasks";
import { events, exchange, fakeApi, PLAN, stored } from "@/lib/chat/fake-api";

import { Conversation } from "./conversation";
import { Day } from "./day";
import { TextsProvider } from "./texts";
import { useAgenda } from "./use-agenda";

const user = userEvent.setup();

beforeEach(() => {
  sessionStorage.clear();
  fakeDialogs();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function Panel() {
  return <Day controls={useAgenda()} />;
}

test("a day and an error of its form are in English", async () => {
  fakeTasks(task("Comprar pan", { duration_minutes: 90 }));
  render(<Panel />, {
    wrapper: ({ children }) => (
      <TextsProvider language="en">{children}</TextsProvider>
    ),
  });
  expect(await screen.findByText("Comprar pan")).toBeDefined();
  expect(screen.getByRole("heading", { name: "Today" })).toBeDefined();
  expect(screen.getByText("Thursday 31 December")).toBeDefined();
  expect(screen.getByText("1 h 30 min")).toBeDefined();

  await user.click(screen.getByRole("button", { name: "Add task" }));
  await user.clear(screen.getByLabelText("Day"));
  await user.click(screen.getByRole("button", { name: "Save" }));
  expect(screen.getByText("The day is missing.")).toBeDefined();
});

test("a plan and what its button sends are in English", async () => {
  const reply = events({
    type: "done",
    reply: "Saved",
    created_at: "2026-12-31T20:00:00Z",
    awaits_deletion: false,
    plan: null,
  });
  const api = fakeApi({
    messages: [stored(...exchange("Organízame el día", "¿Lo guardo?", 0, false, PLAN))],
    chat: [reply],
  });
  render(
    <TextsProvider language="en">
      <Conversation />
    </TextsProvider>,
  );
  expect(await screen.findByText("Plan for Wednesday 13 January")).toBeDefined();
  expect(screen.getByText("30 min (proposed duration)")).toBeDefined();
  expect(screen.getByText("¿Lo guardo?")).toBeDefined();

  await user.click(screen.getByRole("button", { name: "Save plan" }));
  expect(await screen.findAllByText("Saved")).not.toEqual([]);
  expect(api.sent).toEqual(["Yes, save the plan"]);
});
