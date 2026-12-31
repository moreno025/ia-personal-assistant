import type { Task } from "@/lib/agenda/agenda";
import type { Change } from "@/lib/agenda/client";

import styles from "./day.module.css";
import { useTexts } from "./texts";

type Props = {
  task: Task;
  /** Day of the task, when it is not the one on screen. */
  when?: string;
  saving: boolean;
  onOpen: (task: Task) => void;
  onChange: (change: Change) => void;
};

export function TaskItem({ task, when, saving, onOpen, onChange }: Props) {
  const texts = useTexts();
  const { id, title, time, status } = task;
  const minutes = task.duration_minutes;
  const details = [
    when,
    minutes && texts.agenda.duration(Math.floor(minutes / 60), minutes % 60),
    status !== "pending" && texts.agenda.status[status],
  ].filter(Boolean);

  return (
    <div className={styles.task} data-status={status}>
      <label className={styles.check}>
        <input
          type="checkbox"
          aria-label={texts.agenda.done(title)}
          // Not `disabled`, which would lose the focus of the keyboard.
          aria-disabled={saving}
          checked={status === "done"}
          onChange={() =>
            onChange({
              method: "PATCH",
              id,
              body: { status: status === "done" ? "pending" : "done" },
            })
          }
        />
      </label>
      <button type="button" className={styles.open} onClick={() => onOpen(task)}>
        {time && <span className={styles.time}>{time}</span>}
        <span className={styles.text}>
          <span className={styles.name}>{title}</span>
          {details.length > 0 && (
            <span className={styles.details}>{details.join(" · ")}</span>
          )}
        </span>
      </button>
    </div>
  );
}
