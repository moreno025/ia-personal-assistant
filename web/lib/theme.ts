export const THEMES = ["pond", "snow"] as const;

export type Theme = (typeof THEMES)[number];

/** Color of the system around the app: the top of the sky of each theme. */
export const THEME_COLORS: Record<Theme, string> = {
  pond: "#f6ecc6",
  snow: "#16243f",
};

export const THEME_COOKIE = "theme";

const ONE_YEAR_S = 60 * 60 * 24 * 365;

/** Anybody can write a cookie, so any other value is the default theme. */
export function readTheme(value: string | undefined): Theme {
  return THEMES.find((theme) => theme === value) ?? "pond";
}

/** Change the page at once and remember the theme in this browser. */
export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute("content", THEME_COLORS[theme]);
  document.cookie = `${THEME_COOKIE}=${theme}; path=/; max-age=${ONE_YEAR_S}; samesite=lax`;
}
