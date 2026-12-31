import type { Language } from "@/lib/language";

import { en } from "./en";
import { es } from "./es";

/** Every text that a language must have. */
export type Texts = typeof es;

const TEXTS: Record<Language, Texts> = { es, en };

export function textsFor(language: Language): Texts {
  return TEXTS[language];
}
