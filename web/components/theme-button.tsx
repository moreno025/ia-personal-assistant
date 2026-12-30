"use client";

import { useState } from "react";

import { texts } from "@/lib/texts";
import { applyTheme, type Theme, THEMES } from "@/lib/theme";

import styles from "./theme-button.module.css";

export function ThemeButton({ initial }: { initial: Theme }) {
  const [current, setCurrent] = useState(initial);

  function choose(theme: Theme) {
    applyTheme(theme);
    setCurrent(theme);
  }

  return (
    <div role="group" aria-label={texts.theme.title} className={styles.group}>
      {THEMES.map((theme) => (
        <button
          key={theme}
          type="button"
          className={styles.choice}
          aria-label={texts.theme.names[theme]}
          aria-pressed={theme === current}
          title={texts.theme.names[theme]}
          onClick={() => choose(theme)}
        >
          <span className={styles.swatch} data-theme={theme} />
        </button>
      ))}
    </div>
  );
}
