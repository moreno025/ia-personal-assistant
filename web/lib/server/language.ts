import "server-only";

import { cookies } from "next/headers";

import { type Language, LANGUAGE_COOKIE, readLanguage } from "@/lib/language";

export async function currentLanguage(): Promise<Language> {
  return readLanguage((await cookies()).get(LANGUAGE_COOKIE)?.value);
}
