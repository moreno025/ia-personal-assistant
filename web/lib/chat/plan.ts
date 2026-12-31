/** A schedule that a reply proposes, as the API sends it. */
export type Plan = {
  date: string;
  start: string;
  end: string;
  entries: PlanEntry[];
};

export type PlanEntry = {
  title: string;
  time: string;
  /** Null only for a fixed task without duration. */
  duration_minutes: number | null;
  /** The task already had this time. */
  fixed: boolean;
  duration_proposed: boolean;
};
