import { useEffect, useId, useRef, useState } from "react";

import {
  type Push,
  type PushStatus,
  readPush,
  sendTest,
  turnOff,
  turnOn,
} from "@/lib/push/push";

import styles from "./settings.module.css";
import { useTexts } from "./texts";

type Problem = "notTurnedOn" | "notTurnedOff" | "notSent" | "forgotten";

/** Reads the state each time that it appears: it also changes in the system. */
export function Notifications() {
  const { language, settings } = useTexts();
  const texts = settings.notifications;
  const [status, setStatus] = useState<PushStatus | { state: "loading" }>({
    state: "loading",
  });
  const [working, setWorking] = useState(false);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [sent, setSent] = useState(false);
  const group = useRef<HTMLDivElement>(null);
  const id = useId();

  useEffect(() => {
    let shown = true;
    void readPush().then((read) => {
      if (shown) setStatus(read);
    });
    return () => {
      shown = false;
    };
  }, []);

  async function readAgain() {
    group.current?.focus({ preventScroll: true });
    setStatus({ state: "loading" });
    setStatus(await readPush());
  }

  /** Do one thing at a time, and forget what the last one said. */
  async function work(action: () => Promise<Problem | null>) {
    if (working) return;
    setWorking(true);
    setProblem(null);
    setSent(false);
    setProblem(await action());
    setWorking(false);
  }

  const change = (push: Push, isOn: boolean) =>
    work(async () => {
      if (isOn) {
        if (!(await turnOff(push))) return "notTurnedOff";
        setStatus({ state: "off", push });
        return null;
      }
      const result = await turnOn(push, language);
      if (result === "failed") return "notTurnedOn";
      setStatus(result === "denied" ? { state: result } : { state: result, push });
      return null;
    });

  const test = (push: Push) =>
    work(async () => {
      const result = await sendTest(push);
      if (result === "failed") return "notSent";
      if (result === "forgotten") {
        group.current?.focus({ preventScroll: true });
        setStatus({ state: "off", push });
        return "forgotten";
      }
      setSent(true);
      return null;
    });

  return (
    <div
      ref={group}
      role="group"
      aria-labelledby={id}
      tabIndex={-1}
      className={styles.notifications}
    >
      <span id={id}>{texts.title}</span>
      {status.state === "loading" && <p role="status">{texts.loading}</p>}
      {status.state === "failed" && (
        <div role="alert" className={styles.notice}>
          <p>{texts.loadFailed}</p>
          <button type="button" className={styles.primary} onClick={readAgain}>
            {texts.loadAgain}
          </button>
        </div>
      )}
      {(status.state === "unavailable" || status.state === "denied") && (
        <p className={styles.scope}>{texts[status.state]}</p>
      )}
      {"push" in status && (
        <label className={styles.check}>
          <input
            type="checkbox"
            checked={status.state === "on"}
            aria-disabled={working}
            onChange={() => void change(status.push, status.state === "on")}
          />
          {texts.turnOn}
        </label>
      )}
      {status.state === "on" && (
        <button
          type="button"
          className={styles.choice}
          aria-disabled={working}
          onClick={() => void test(status.push)}
        >
          {texts.test}
        </button>
      )}
      <p role="status">{sent && texts.sent}</p>
      <p role="alert" className={problem ? styles.notice : undefined}>
        {problem && texts.problems[problem]}
      </p>
    </div>
  );
}
