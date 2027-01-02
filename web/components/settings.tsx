"use client";

import { useRouter } from "next/navigation";
import { type KeyboardEvent, useEffect, useRef, useState } from "react";

import { LANGUAGES, rememberLanguage } from "@/lib/language";
import { applyTheme, type Theme, THEMES } from "@/lib/theme";

import { AssistantSettings } from "./assistant-settings";
import { Choice } from "./choice";
import { Memories } from "./memories";
import { Notifications } from "./notifications";
import { Phrases } from "./phrases";
import styles from "./settings.module.css";
import { SignOut } from "./sign-out";
import { useTexts } from "./texts";

/** Each language is written in itself, so that anybody can find their own. */
const LANGUAGE_NAMES = { es: "Español", en: "English" };

const TABS = ["preferences", "memories", "phrases"] as const;

type Tab = (typeof TABS)[number];

type Props = { theme: Theme; onClose?: () => void };

/** The button that opens the panel, and the panel. */
export function Settings({ theme: initial, onClose }: Props) {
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
          onClose={() => {
            setOpen(false);
            onClose?.();
          }}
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
  const dialog = useRef<HTMLDialogElement>(null);
  const [tab, setTab] = useState<Tab>("preferences");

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
      <Tabs current={tab} onChoose={setTab} />
      {/* Only the chosen one, so that each one loads when it is shown. */}
      <div role="tabpanel" id="settings-panel" aria-labelledby={`tab-${tab}`}>
        {tab === "preferences" && (
          <Preferences theme={theme} onTheme={onTheme} />
        )}
        {tab === "memories" && <Memories />}
        {tab === "phrases" && <Phrases />}
      </div>
    </dialog>
  );
}

type TabsProps = { current: Tab; onChoose: (tab: Tab) => void };

function Tabs({ current, onChoose }: TabsProps) {
  const texts = useTexts().settings;
  const list = useRef<HTMLDivElement>(null);

  function press(event: KeyboardEvent) {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const step = event.key === "ArrowRight" ? 1 : -1;
    const next = TABS.at((TABS.indexOf(current) + step) % TABS.length)!;
    onChoose(next);
    list.current?.querySelector<HTMLElement>(`#tab-${next}`)?.focus();
  }

  return (
    <div
      ref={list}
      role="tablist"
      aria-label={texts.title}
      className={styles.tabs}
      onKeyDown={press}
    >
      {TABS.map((tab) => (
        <button
          key={tab}
          id={`tab-${tab}`}
          type="button"
          role="tab"
          aria-selected={tab === current}
          aria-controls="settings-panel"
          tabIndex={tab === current ? 0 : -1}
          onClick={() => onChoose(tab)}
        >
          {texts.tabs[tab]}
        </button>
      ))}
    </div>
  );
}

function Preferences({ theme, onTheme }: Omit<PanelProps, "onClose">) {
  const texts = useTexts();
  const router = useRouter();

  return (
    <>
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
    </>
  );
}
