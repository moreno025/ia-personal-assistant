"use client";

import Link from "next/link";
import { type ReactNode, useRef, useState } from "react";
import { flushSync } from "react-dom";

import { texts } from "@/lib/texts";
import type { Theme } from "@/lib/theme";

import { Conversation } from "./conversation";
import { Greeting } from "./greeting";
import styles from "./home.module.css";
import { Koi } from "./koi";
import { SignOut } from "./sign-out";
import { ThemeButton } from "./theme-button";

type Props = {
  theme: Theme;
  landscape: ReactNode;
};

export function Home({ theme, landscape }: Props) {
  // Only matters on a wide screen: on a narrow one the chat is always visible.
  const [chatOpen, setChatOpen] = useState(false);
  const field = useRef<HTMLTextAreaElement>(null);
  const openButton = useRef<HTMLButtonElement>(null);

  // A hidden element cannot receive the focus, so the page is updated first.
  function openChat() {
    flushSync(() => setChatOpen(true));
    field.current?.focus({ preventScroll: true });
  }

  function closeChat() {
    flushSync(() => setChatOpen(false));
    openButton.current?.focus({ preventScroll: true });
  }

  return (
    <div className={styles.home} data-chat={chatOpen ? "open" : "closed"}>
      <header className={styles.bar}>
        <nav className={styles.wide} aria-label={texts.sections}>
          <Link href="/" aria-current="page" className={styles.section}>
            {texts.home}
          </Link>
        </nav>
        <ThemeButton initial={theme} />
        <div className={styles.wide}>
          <SignOut />
        </div>
      </header>
      <main className={styles.main}>
        <div className={styles.scene}>
          <div className={styles.landscape}>{landscape}</div>
          <Greeting />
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
              <div className={styles.narrow}>
                <SignOut />
              </div>
            </div>
            <Conversation field={field} />
          </div>
        </div>
      </main>
    </div>
  );
}
