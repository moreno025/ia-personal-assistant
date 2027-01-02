import { useEffect, useEffectEvent, useRef, useState } from "react";

import { loadPhraseOfToday } from "@/lib/phrases/client";
import type { Phrase } from "@/lib/phrases/phrases";

/** The phrase of today, read again when the user comes back to the app. */
export function usePhrase() {
  const [phrase, setPhrase] = useState<Phrase | null>(null);
  const lastLoad = useRef(0);

  async function reload() {
    const load = ++lastLoad.current;
    const answer = await loadPhraseOfToday();
    // A failure keeps the phrase that was on screen.
    if (load === lastLoad.current && answer !== undefined) setPhrase(answer);
  }

  const onReturn = useEffectEvent(() => void reload());

  useEffect(() => {
    onReturn();
    const whenVisible = () => {
      if (document.visibilityState === "visible") onReturn();
    };
    document.addEventListener("visibilitychange", whenVisible);
    return () => document.removeEventListener("visibilitychange", whenVisible);
  }, []);

  return { phrase, reload };
}
