import { useRef, useState } from "react";
import { flushSync } from "react-dom";

import type { Task } from "@/lib/agenda/agenda";
import type { Change } from "@/lib/agenda/client";
import { describeDay, describeWeek } from "@/lib/agenda/dates";

import styles from "./day.module.css";
import { DeleteConfirmation } from "./delete-confirmation";
import { TaskItem } from "./task-item";
import { useTexts } from "./texts";

type Props = {
  tasks: Task[];
  today: string;
  saving: string[];
  onOpen: (task: Task) => void;
  onChange: (change: Change) => void;
};

export function OverdueTasks({ tasks, today, saving, ...actions }: Props) {
  const texts = useTexts();
  return (
    <section
      className={styles.overdue}
      aria-label={texts.agenda.groups.overdue}
    >
      <h3>{texts.agenda.groups.overdue}</h3>
      <ul className={styles.list}>
        {tasks.map((task) => (
          <li key={task.id}>
            <OverdueTask
              task={task}
              today={today}
              saving={saving.includes(task.id)}
              {...actions}
            />
          </li>
        ))}
      </ul>
    </section>
  );
}

type ItemProps = Omit<Props, "tasks" | "saving"> & {
  task: Task;
  saving: boolean;
};

function OverdueTask({ task, today, saving, onOpen, onChange }: ItemProps) {
  const texts = useTexts();
  const [asksToDelete, setAsksToDelete] = useState(false);
  const deleteButton = useRef<HTMLButtonElement>(null);
  const { id, title } = task;

  const button = (action: string, onPress: () => void) => (
    <button
      type="button"
      aria-label={texts.agenda.actionOn(action, title)}
      aria-disabled={saving}
      onClick={onPress}
    >
      {action}
    </button>
  );

  return (
    <>
      <TaskItem
        task={task}
        when={
          task.whole_week
            ? describeWeek(task.date, texts)
            : describeDay(task.date, today, texts)
        }
        saving={saving}
        onOpen={onOpen}
        onChange={onChange}
      />
      {asksToDelete ? (
        <DeleteConfirmation
          question={texts.agenda.confirmDelete(title)}
          saving={saving}
          onConfirm={() => onChange({ method: "DELETE", id })}
          onKeep={() => {
            flushSync(() => setAsksToDelete(false));
            deleteButton.current?.focus({ preventScroll: true });
          }}
        />
      ) : (
        <div className={styles.choices}>
          {button(texts.agenda.moveToToday, () =>
            onChange({ method: "PATCH", id, body: { date: today } }),
          )}
          {button(texts.agenda.skip, () =>
            onChange({ method: "PATCH", id, body: { status: "skipped" } }),
          )}
          <button
            ref={deleteButton}
            type="button"
            aria-label={texts.agenda.actionOn(texts.agenda.delete, title)}
            onClick={() => setAsksToDelete(true)}
          >
            {texts.agenda.delete}
          </button>
        </div>
      )}
    </>
  );
}
