export const KINDS = ["taste", "concern", "wish", "about"] as const;

export type MemoryKind = (typeof KINDS)[number];

/** Something that the assistant remembers, as the API sends it. */
export type Memory = {
  id: string;
  kind: MemoryKind;
  content: string;
  reason: string | null;
};

/** What the API sends: from oldest to newest, and how many there can be. */
export type Remembered = { memories: Memory[]; limit: number };

export type MemoryChange = Omit<Memory, "id">;

/** Reasons of the API that the page can explain. */
export const MEMORY_REJECTIONS = ["blank", "too_long", "repeated"] as const;

export type MemoryRejection = (typeof MEMORY_REJECTIONS)[number];

export function isMemoryRejection(code: unknown): code is MemoryRejection {
  return MEMORY_REJECTIONS.some((known) => known === code);
}

/** Why a change was not saved. */
export type Problem = MemoryRejection | "unavailable" | "expired";

export type MemoriesState = {
  load: "loading" | "ready" | "failed" | "expired";
  /** Null until they arrive. */
  remembered: Remembered | null;
  saving: boolean;
  /** The memory whose last change was not saved. */
  problem: { id: string; reason: Problem } | null;
  /** The last change was for a memory that was already deleted. */
  gone: boolean;
};

export type MemoriesEvent =
  | { type: "load" }
  | { type: "loaded"; remembered: Remembered }
  | { type: "load-failed" }
  | { type: "load-expired" }
  | { type: "change" }
  | { type: "corrected"; memory: Memory }
  | { type: "deleted"; id: string }
  | { type: "gone"; id: string }
  | { type: "not-saved"; id: string; reason: Problem }
  | { type: "forget-problem" };

export const EMPTY_MEMORIES: MemoriesState = {
  load: "loading",
  remembered: null,
  saving: false,
  problem: null,
  gone: false,
};

export function reduceMemories(
  state: MemoriesState,
  event: MemoriesEvent,
): MemoriesState {
  const settled = { ...state, saving: false, problem: null, gone: false };
  switch (event.type) {
    case "load":
      return EMPTY_MEMORIES;
    case "loaded":
      return { ...EMPTY_MEMORIES, load: "ready", remembered: event.remembered };
    case "load-failed":
      return { ...EMPTY_MEMORIES, load: "failed" };
    case "load-expired":
      return { ...EMPTY_MEMORIES, load: "expired" };
    case "change":
      return { ...settled, saving: true };
    case "corrected":
      return withMemories(settled, (memories) =>
        memories.map((memory) =>
          memory.id === event.memory.id ? event.memory : memory,
        ),
      );
    case "deleted":
    case "gone":
      return withMemories({ ...settled, gone: event.type === "gone" }, (memories) =>
        memories.filter((memory) => memory.id !== event.id),
      );
    case "not-saved":
      return { ...settled, problem: { id: event.id, reason: event.reason } };
    case "forget-problem":
      return { ...state, problem: null };
  }
}

function withMemories(
  state: MemoriesState,
  change: (memories: Memory[]) => Memory[],
): MemoriesState {
  const { remembered } = state;
  return {
    ...state,
    remembered: remembered && {
      ...remembered,
      memories: change(remembered.memories),
    },
  };
}
