export const LANGUAGES = ["es", "en"] as const;

/** Language of the interface, which is not the one of the assistant. */
export type Language = (typeof LANGUAGES)[number];

export const LANGUAGE_COOKIE = "language";

const ONE_YEAR_S = 60 * 60 * 24 * 365;

/** Anybody can write a cookie, so any other value is the default language. */
export function readLanguage(value: string | undefined): Language {
  return LANGUAGES.find((language) => language === value) ?? "es";
}

/** Remember the language in this browser. The server reads it to draw the page. */
export function rememberLanguage(language: Language): void {
  document.cookie = `${LANGUAGE_COOKIE}=${language}; path=/; max-age=${ONE_YEAR_S}; samesite=lax`;
}
