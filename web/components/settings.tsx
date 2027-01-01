"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { LANGUAGES, rememberLanguage } from "@/lib/language";
import { applyTheme, type Theme, THEMES } from "@/lib/theme";

import { AssistantSettings } from "./assistant-settings";
import { Choice } from "./choice";
import { Notifications } from "./notifications";
import styles from "./settings.module.css";
import { SignOut } from "./sign-out";
import { useTexts } from "./texts";

/** Each language is written in itself, so that anybody can find their own. */
const LANGUAGE_NAMES = { es: "Español", en: "English" };

/** The button that opens the panel, and the panel. */
export function Settings({ theme: initial }: { theme: Theme }) {
  const texts = useTexts();
  const [open, setOpen] = useState(false);
  // Here and not in the panel, which forgets everything when it closes.
  const [theme, setTheme] = useState(initial);

  return (
    <>
      <button
        type="button"
        className={styles.open}
        aria-haspopup="dialog"
        onClick={() => setOpen(true)}
      >
        <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true">
          <path
            d="M3 6h8M17 6h2M3 16h2M11 16h8M14 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5ZM8 13.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          />
        </svg>
        <span className={styles.name}>{texts.settings.title}</span>
      </button>
      {open && (
        <Panel
          theme={theme}
          onTheme={(chosen) => {
            applyTheme(chosen);
            setTheme(chosen);
          }}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
}

type PanelProps = {
  theme: Theme;
  onTheme: (theme: Theme) => void;
  onClose: () => void;
};

function Panel({ theme, onTheme, onClose }: PanelProps) {
  const texts = useTexts();
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);

  return (
    <dialog
      ref={dialog}
      className={styles.panel}
      aria-labelledby="settings"
      onClose={onClose}
    >
      <div className={styles.top}>
        <h2 id="settings">{texts.settings.title}</h2>
        {/* Closing it, and not only removing it, gives the focus back. */}
        <button type="button" onClick={() => dialog.current?.close()}>
          {texts.settings.close}
        </button>
      </div>
      <section className={styles.group} aria-labelledby="app-settings">
        <h3 id="app-settings">{texts.settings.app.title}</h3>
        <p className={styles.scope}>{texts.settings.app.scope}</p>
        <Choice
          label={texts.theme.title}
          options={THEMES.map((name) => ({
            value: name,
            name: texts.theme.names[name],
            icon: <span className={styles.swatch} data-theme={name} />,
          }))}
          current={theme}
          onChoose={onTheme}
        />
        <Choice
          label={texts.settings.app.language}
          options={LANGUAGES.map((language) => ({
            value: language,
            name: LANGUAGE_NAMES[language],
          }))}
          current={texts.language}
          onChoose={(language) => {
            rememberLanguage(language);
            router.refresh();
          }}
        />
        <Notifications />
      </section>
      <AssistantSettings />
      <SignOut />
    </dialog>
  );
}
