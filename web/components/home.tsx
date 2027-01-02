"use client";

import Link from "next/link";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import { registerAgain } from "@/lib/push/push";
import type { Theme } from "@/lib/theme";

import { Conversation } from "./conversation";
import { Day } from "./day";
import { Greeting } from "./greeting";
import styles from "./home.module.css";
import { Koi } from "./koi";
import { NewVersion } from "./new-version";
import { PhraseOfToday } from "./phrase";
import { Settings } from "./settings";
import { useTexts } from "./texts";
import { useAgenda } from "./use-agenda";
import { usePhrase } from "./use-phrase";

const TABS = ["chat", "day"] as const;

type Props = {
  theme: Theme;
  version: string;
  landscape: ReactNode;
};

export function Home({ theme, version, landscape }: Props) {
  const texts = useTexts();
  const agenda = useAgenda();
  const { phrase, reload: reloadPhrase } = usePhrase();
  // Only matters on a narrow screen.
  const [tab, setTab] = useState<(typeof TABS)[number]>("chat");
  // Only matters on a wide screen.
  const [chatOpen, setChatOpen] = useState(false);
  const field = useRef<HTMLTextAreaElement>(null);
  const openButton = useRef<HTMLButtonElement>(null);

  // The system can change the address of a device, and the user its language.
  useEffect(() => {
    void registerAgain(texts.language);
  }, [texts.language]);

  // A hidden element cannot receive the focus, so the page is updated first.
  function openChat() {
    flushSync(() => setChatOpen(true));
    field.current?.focus({ preventScroll: true });
  }

  function showReview() {
    setChatOpen(true);
    setTab("chat");
  }

  function closeChat() {
    flushSync(() => setChatOpen(false));
    openButton.current?.focus({ preventScroll: true });
  }

  return (
    <div
      className={styles.home}
      data-chat={chatOpen ? "open" : "closed"}
      data-tab={tab}
    >
      <header className={styles.bar}>
        <nav className={styles.wide} aria-label={texts.sections}>
          <Link href="/" aria-current="page" className={styles.section}>
            {texts.home}
          </Link>
        </nav>
        <Settings theme={theme} onClose={() => void reloadPhrase()} />
      </header>
      <main className={styles.main}>
        <div className={styles.center}>
          <div className={styles.scene}>
            <div className={styles.landscape}>{landscape}</div>
            <Greeting />
            <PhraseOfToday phrase={phrase} />
          </div>
          <NewVersion version={version} className={styles.notice} />
          <div className={styles.day}>
            <Day controls={agenda} />
          </div>
          <button
            ref={openButton}
            type="button"
            className={styles.open}
            onClick={openChat}
          >
            <Koi />
            {texts.chat.open}
          </button>
        </div>
        <div className={styles.panel}>
          <div className={styles.chat}>
            <div className={styles.top}>
              <Koi />
              <h2>{texts.chat.assistant}</h2>
              <button type="button" className={styles.close} onClick={closeChat}>
                {texts.chat.close}
              </button>
            </div>
            <Conversation
              field={field}
              onReplyEnd={() => void agenda.reload()}
              onReview={showReview}
            />
          </div>
        </div>
        <nav className={styles.tabs} aria-label={texts.sections}>
          {TABS.map((name) => (
            <button
              key={name}
              type="button"
              aria-current={tab === name ? "page" : undefined}
              onClick={() => setTab(name)}
            >
              {texts.tabs[name]}
            </button>
          ))}
        </nav>
      </main>
    </div>
  );
}
