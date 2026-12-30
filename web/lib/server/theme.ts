import "server-only";

import { cookies } from "next/headers";

import { readTheme, type Theme, THEME_COOKIE } from "@/lib/theme";

export async function currentTheme(): Promise<Theme> {
  return readTheme((await cookies()).get(THEME_COOKIE)?.value);
}
