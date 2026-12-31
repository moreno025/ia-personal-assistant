"use client";

import { createContext, type ReactNode, useContext } from "react";

import type { Language } from "@/lib/language";
import { type Texts, textsFor } from "@/lib/texts";

const LanguageContext = createContext<Language>("es");

type Props = { language: Language; children: ReactNode };

/** Receives the language and not its texts, because some of them are functions. */
export function TextsProvider({ language, children }: Props) {
  return <LanguageContext value={language}>{children}</LanguageContext>;
}

export function useTexts(): Texts {
  return textsFor(useContext(LanguageContext));
}
