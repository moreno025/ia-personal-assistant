import Link from "next/link";
import { useEffect, useReducer, useRef } from "react";

import { changeSettings, loadSettings } from "@/lib/settings/client";
import {
  ASSISTANT_LANGUAGES,
  type AssistantLanguage,
  EMPTY_SETTINGS,
  type Level,
  LEVELS,
  reduceSettings,
  REVIEW_TIMES,
  type SettingsChange,
  TONES,
} from "@/lib/settings/settings";

import { Choice } from "./choice";
import styles from "./settings.module.css";
import { useTexts } from "./texts";

/** Loads the settings each time that it appears: they also change by talking. */
export function AssistantSettings() {
  const texts = useTexts().settings.assistant;
  const [state, dispatch] = useReducer(reduceSettings, EMPTY_SETTINGS);
  const heading = useRef<HTMLHeadingElement>(null);
  const { load, settings, saving, notSaved } = state;

  useEffect(() => {
    let shown = true;
    void loadSettings((event) => {
      if (shown) dispatch(event);
    });
    return () => {
      shown = false;
    };
  }, []);

  function change(changed: SettingsChange) {
    if (!saving) void changeSettings(changed, dispatch);
  }

  const level = settings?.levels[settings.language];

  return (
    <section className={styles.group} aria-labelledby="assistant-settings">
      <h3 id="assistant-settings" ref={heading} tabIndex={-1}>
        {texts.title}
      </h3>
      <p className={styles.scope}>{texts.scope}</p>
      {load === "loading" && <p role="status">{texts.loading}</p>}
      {load === "failed" && (
        <div role="alert" className={styles.notice}>
          <p>{texts.loadFailed}</p>
          <button
            type="button"
            className={styles.primary}
            onClick={() => {
              heading.current?.focus({ preventScroll: true });
              void loadSettings(dispatch);
            }}
          >
            {texts.loadAgain}
          </button>
        </div>
      )}
      {load === "expired" && (
        <div role="alert" className={styles.notice}>
          <p>{texts.expired}</p>
          <Link href="/login" prefetch={false} className={styles.primary}>
            {texts.signIn}
          </Link>
        </div>
      )}
      {settings && (
        <>
          <label className={styles.field}>
            {texts.language}
            <select
              value={settings.language}
              aria-disabled={saving}
              onChange={(event) =>
                change({ language: event.target.value as AssistantLanguage })
              }
            >
              {ASSISTANT_LANGUAGES.map((language) => (
                <option key={language} value={language}>
                  {texts.languages[language]}
                </option>
              ))}
            </select>
          </label>
          {settings.language !== "es" && (
            <label className={styles.check}>
              <input
                type="checkbox"
                checked={settings.practice}
                aria-disabled={saving}
                onChange={(event) => change({ practice: event.target.checked })}
              />
              {texts.practice}
            </label>
          )}
          {settings.language !== "es" && settings.practice && (
            <>
              <label className={styles.field}>
                {texts.level}
                <select
                  value={level ?? ""}
                  aria-disabled={saving}
                  onChange={(event) =>
                    change({ level: event.target.value as Level })
                  }
                >
                  {!level && (
                    <option value="" disabled>
                      {texts.noLevel}
                    </option>
                  )}
                  {LEVELS.map((name) => (
                    <option key={name}>{name}</option>
                  ))}
                </select>
              </label>
              {!level && <p className={styles.scope}>{texts.withoutLevel}</p>}
            </>
          )}
          <Choice
            label={texts.casualness}
            options={TONES.map((tone) => ({
              value: tone,
              name: texts.tones[tone],
            }))}
            current={settings.casualness}
            saving={saving}
            onChoose={(casualness) => change({ casualness })}
          />
          <label className={styles.field}>
            {texts.reviewTime}
            <select
              value={settings.review_time}
              aria-disabled={saving}
              aria-describedby="review-time-delay"
              onChange={(event) => change({ review_time: event.target.value })}
            >
              {REVIEW_TIMES.map((time) => (
                <option key={time}>{time}</option>
              ))}
            </select>
          </label>
          <p id="review-time-delay" className={styles.scope}>
            {texts.reviewDelay}
          </p>
        </>
      )}
      <p role="alert" className={notSaved ? styles.notice : undefined}>
        {notSaved && texts.notSaved}
      </p>
    </section>
  );
}
