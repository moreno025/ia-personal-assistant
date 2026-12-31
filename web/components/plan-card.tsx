import { type ReactNode, useId } from "react";

import { describeDay } from "@/lib/agenda/dates";
import type { Plan, PlanEntry } from "@/lib/chat/plan";
import type { Texts } from "@/lib/texts";

import styles from "./plan-card.module.css";
import { useTexts } from "./texts";

type Props = {
  plan: Plan;
  /** Buttons to answer it, while it can still be confirmed. */
  actions?: ReactNode;
};

export function PlanCard({ plan, actions }: Props) {
  const texts = useTexts();
  const title = useId();

  return (
    <div role="group" aria-labelledby={title} className={styles.card}>
      <p id={title} className={styles.title}>
        {texts.chat.plan.title(describeDay(plan.date, plan.date, texts))}
      </p>
      <p className={styles.details}>
        {texts.chat.plan.hours(plan.start, plan.end)}
      </p>
      <ol className={styles.entries}>
        {plan.entries.map((entry, position) => (
          <li key={position} data-fixed={entry.fixed}>
            <span className={styles.time}>{entry.time}</span>
            <span className={styles.text}>
              <span>{entry.title}</span>
              <span className={styles.details}>{describe(entry, texts)}</span>
            </span>
          </li>
        ))}
      </ol>
      {actions}
    </div>
  );
}

function describe(
  { duration_minutes: minutes, duration_proposed, fixed }: PlanEntry,
  texts: Texts,
): string {
  const duration =
    minutes && texts.agenda.duration(Math.floor(minutes / 60), minutes % 60);
  return [
    duration &&
      (duration_proposed
        ? texts.chat.plan.proposedDuration(duration)
        : duration),
    fixed && texts.chat.plan.fixed,
  ]
    .filter(Boolean)
    .join(" · ");
}
