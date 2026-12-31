"use client";

import { useSyncExternalStore } from "react";

import { greetingAt } from "@/lib/greeting";

import styles from "./greeting.module.css";
import { useTexts } from "./texts";

const CHECK_EVERY_MS = 60_000;

const DATE: Intl.DateTimeFormatOptions = {
  weekday: "long",
  day: "numeric",
  month: "long",
};

function onHourChange(update: () => void): () => void {
  const timer = setInterval(update, CHECK_EVERY_MS);
  document.addEventListener("visibilitychange", update);
  return () => {
    clearInterval(timer);
    document.removeEventListener("visibilitychange", update);
  };
}

const currentHour = () => new Date().setMinutes(0, 0, 0);

/** The server does not know the time of the device, so it leaves the space empty. */
const unknownHour = () => null;

export function Greeting() {
  const texts = useTexts();
  const hour = useSyncExternalStore<number | null>(
    onHourChange,
    currentHour,
    unknownHour,
  );
  const now = hour === null ? null : new Date(hour);

  return (
    <div className={styles.greeting}>
      <h1>{now && texts.greeting[greetingAt(now.getHours())]}</h1>
      <p className={styles.date}>
        {now && new Intl.DateTimeFormat(texts.locale, DATE).format(now)}
      </p>
    </div>
  );
}
