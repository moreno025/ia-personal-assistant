// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { fakeDialogs, fakeTasks } from "@/lib/agenda/fake-tasks";
import { fakeApi, stored } from "@/lib/chat/fake-api";
import { textsFor } from "@/lib/texts";
import { askVersion, openNewVersion } from "@/lib/version";

import { Home } from "./home";
import { NewVersion } from "./new-version";
import { TextsProvider } from "./texts";

const texts = textsFor("es");

vi.mock("next/navigation", () => ({ useRouter: () => ({}) }));
vi.mock("@/app/login/actions", () => ({ signOut: vi.fn() }));
vi.mock("@/lib/version", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/version")>()),
  askVersion: vi.fn(),
  openNewVersion: vi.fn(),
}));

const published = (version: string | null) =>
  vi.mocked(askVersion).mockResolvedValue(version && { version });

const goTo = (state: DocumentVisibilityState) =>
  act(async () => {
    vi.spyOn(document, "visibilityState", "get").mockReturnValue(state);
    document.dispatchEvent(new Event("visibilitychange"));
  });

beforeEach(() => {
  sessionStorage.clear();
  fakeDialogs();
});

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test("the notice appears when returning, and nothing reloads on its own", async () => {
  render(<NewVersion version="v1" />);
  const announced = screen.getByRole("status");
  published("v2");
  await goTo("hidden");
  expect(askVersion).not.toHaveBeenCalled();
  expect(announced.textContent).toBe("");

  await goTo("visible");
  expect(announced.textContent).toContain(texts.newVersion.notice);
  expect(openNewVersion).not.toHaveBeenCalled();
  await userEvent.click(
    screen.getByRole("button", { name: texts.newVersion.update }),
  );
  expect(openNewVersion).toHaveBeenCalledOnce();
});

test.each([["the same version", "v1"], ["no connection", null]])(
  "with %s there is no notice",
  async (_, version) => {
    published(version);
    render(<NewVersion version="v1" />);
    await goTo("visible");
    expect(askVersion).toHaveBeenCalledOnce();
    expect(screen.getByRole("status").textContent).toBe("");
  },
);

test("the notice is in the language of the interface", async () => {
  published("v2");
  render(
    <TextsProvider language="en">
      <NewVersion version="v1" />
    </TextsProvider>,
  );
  await goTo("visible");
  expect(screen.getByRole("button", { name: "Update" })).toBeDefined();
});

test("the text being written is kept after updating", async () => {
  fakeApi({ messages: [stored()] }, fakeTasks());
  const open = async () => {
    const page = render(<Home theme="pond" version="v1" landscape={null} />);
    await waitFor(() => expect(screen.queryByText(texts.chat.loading)).toBeNull());
    return page;
  };
  const field = () => screen.getByLabelText<HTMLTextAreaElement>(texts.chat.field);
  // Loading the page again creates everything from the beginning.
  const { unmount } = await open();
  await userEvent.type(field(), "A medias");
  unmount();
  await open();
  expect(field().value).toBe("A medias");
});
