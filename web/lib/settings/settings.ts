export const ASSISTANT_LANGUAGES = ["es", "en", "fr", "it"] as const;
export const LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
export const TONES = ["formal", "buddy", "unfiltered"] as const;

/** Every quarter of an hour from 18:00 to 23:00, as the API accepts them. */
export const REVIEW_TIMES = Array.from({ length: 21 }, (_, quarter) => {
  const minutes = 18 * 60 + quarter * 15;
  return `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, "0")}`;
});

export type AssistantLanguage = (typeof ASSISTANT_LANGUAGES)[number];
export type Level = (typeof LEVELS)[number];
export type Tone = (typeof TONES)[number];

/** The settings of the assistant, as the API sends them. */
export type AssistantSettings = {
  language: AssistantLanguage;
  practice: boolean;
  levels: Partial<Record<AssistantLanguage, Level>>;
  casualness: Tone;
  review_time: string;
};

/** What is not sent stays the same. The level is the one of the language. */
export type SettingsChange = Partial<
  Omit<AssistantSettings, "levels"> & { level: Level }
>;

export type SettingsState = {
  load: "loading" | "ready" | "failed" | "expired";
  /** The last values that the API confirmed. */
  settings: AssistantSettings | null;
  saving: boolean;
  notSaved: boolean;
};

export type SettingsEvent =
  | { type: "load" }
  | { type: "loaded"; settings: AssistantSettings }
  | { type: "load-failed" }
  | { type: "change" }
  | { type: "changed"; settings: AssistantSettings }
  | { type: "change-failed" }
  | { type: "expired" };

export const EMPTY_SETTINGS: SettingsState = {
  load: "loading",
  settings: null,
  saving: false,
  notSaved: false,
};

export function reduceSettings(
  state: SettingsState,
  event: SettingsEvent,
): SettingsState {
  switch (event.type) {
    case "load":
      return EMPTY_SETTINGS;
    case "loaded":
    case "changed":
      return { ...EMPTY_SETTINGS, load: "ready", settings: event.settings };
    case "load-failed":
      return { ...EMPTY_SETTINGS, load: "failed" };
    case "change":
      return { ...state, saving: true, notSaved: false };
    case "change-failed":
      return { ...state, saving: false, notSaved: true };
    case "expired":
      return { ...EMPTY_SETTINGS, load: "expired" };
  }
}
