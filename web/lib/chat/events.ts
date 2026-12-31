import type { Plan } from "./plan";

/** One line of the reply of the API. */
export type StreamEvent =
  | { type: "text"; text: string }
  | { type: "discard" }
  | {
      type: "done";
      reply: string;
      created_at: string;
      awaits_deletion: boolean;
      plan: Plan | null;
    }
  | {
      type: "error";
      code: "unavailable" | "incomplete";
      changes_saved: boolean;
    };
