import { type SubmitEvent, useEffect, useId, useRef, useState } from "react";

import type { ChangeResult, Rejection, Task } from "@/lib/agenda/agenda";
import type { Change } from "@/lib/agenda/client";
import { describeDay, describeWeek } from "@/lib/agenda/dates";
import {
  changesOf,
  emptyValues,
  type FormValues,
  toTask,
  valuesOf,
} from "@/lib/agenda/form";

import styles from "./day.module.css";
import { DeleteConfirmation } from "./delete-confirmation";
import { useTexts } from "./texts";

type FormError = Rejection | "unavailable" | "incompleteTime";

type Props = {
  /** Null to add a task. */
  task: Task | null;
  day: string;
  today: string;
  onChange: (change: Change) => Promise<ChangeResult>;
  onClose: () => void;
};

export function TaskForm({ task, day, today, onChange, onClose }: Props) {
  const texts = useTexts();
  const form = texts.agenda.form;
  const dialog = useRef<HTMLDialogElement>(null);
  const [values, setValues] = useState<FormValues>(() =>
    task ? valuesOf(task) : emptyValues(day, today),
  );
  const [error, setError] = useState<FormError | null>(null);
  const [saving, setSaving] = useState(false);
  const [asksToDelete, setAsksToDelete] = useState(false);
  const id = useId();
  const closed = task !== null && task.status !== "pending";

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);

  // Closing it, and not only removing it, gives the focus back.
  const close = () => dialog.current?.close();

  function write(changed: Partial<FormValues>) {
    setValues((current) => ({ ...current, ...changed }));
  }

  async function send(change: Change) {
    if (saving) return;
    setSaving(true);
    setError(null);
    const result = await onChange(change);
    setSaving(false);
    if (
      result === "saved" ||
      result === "gone" ||
      result === "not_pending" ||
      result === "expired"
    ) {
      close();
    } else {
      setAsksToDelete(false);
      setError(result);
    }
  }

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const time = event.currentTarget.elements.namedItem("time");
    if (time instanceof HTMLInputElement && time.validity.badInput) {
      return setError("incompleteTime");
    }
    const written = toTask(values);
    if (typeof written === "string") return setError(written);
    if (!task) return void send({ method: "POST", body: written });
    const body = changesOf(task, written);
    if (!body) return close();
    void send({ method: "PATCH", id: task.id, body });
  }

  const deletion = task && asksToDelete && (
    <DeleteConfirmation
      question={texts.agenda.confirmDelete(task.title)}
      saving={saving}
      onConfirm={() => void send({ method: "DELETE", id: task.id })}
      onKeep={() => setAsksToDelete(false)}
    />
  );
  const deleteButton = task && (
    <button
      type="button"
      className={styles.secondary}
      onClick={() => setAsksToDelete(true)}
    >
      {texts.agenda.delete}
    </button>
  );

  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-labelledby={`${id}-heading`}
      onClose={onClose}
    >
      <form noValidate onSubmit={submit}>
        <h2 id={`${id}-heading`}>
          {closed ? task.title : task ? form.edit : form.add}
        </h2>
        {closed ? (
          <p>
            {texts.agenda.status[task.status as "done" | "skipped"]} ·{" "}
            {task.whole_week
              ? describeWeek(task.date, texts)
              : describeDay(task.date, today, texts)}
          </p>
        ) : (
          <>
            <label className={styles.input}>
              {form.title}
              <input
                name="title"
                value={values.title}
                autoComplete="off"
                onChange={(event) => write({ title: event.target.value })}
              />
            </label>
            <label className={styles.input}>
              {form.day}
              <input
                name="date"
                type="date"
                value={values.date}
                onChange={(event) => write({ date: event.target.value })}
              />
            </label>
            <label className={styles.option}>
              <input
                name="week"
                type="checkbox"
                checked={values.wholeWeek}
                onChange={(event) => {
                  const wholeWeek = event.target.checked;
                  // The Monday of the current week can have passed already.
                  const past = !wholeWeek && values.date && values.date < today;
                  write({ wholeWeek, ...(past ? { date: today } : {}) });
                }}
              />
              {form.wholeWeek}
            </label>
            {values.wholeWeek && values.date && (
              <p className={styles.details}>{describeWeek(values.date, texts)}</p>
            )}
            <label className={styles.input}>
              {form.time}
              <input
                name="time"
                type="time"
                value={values.wholeWeek ? "" : values.time}
                disabled={values.wholeWeek}
                onChange={(event) => write({ time: event.target.value })}
              />
            </label>
            <label className={styles.input}>
              {form.duration}
              <input
                name="duration"
                inputMode="numeric"
                autoComplete="off"
                value={values.duration}
                onChange={(event) => write({ duration: event.target.value })}
              />
            </label>
          </>
        )}
        <p role="alert" className={error ? styles.notice : undefined}>
          {error &&
            (error === "incompleteTime"
              ? form.incompleteTime
              : form.errors[error])}
        </p>
        {deletion || (
          <div className={styles.buttons}>
            {closed ? (
              <button
                type="button"
                className={styles.primary}
                aria-disabled={saving}
                onClick={() =>
                  void send({
                    method: "PATCH",
                    id: task.id,
                    body: { status: "pending" },
                  })
                }
              >
                {form.reopen}
              </button>
            ) : (
              <button
                type="submit"
                className={styles.primary}
                aria-disabled={saving}
              >
                {saving ? form.saving : form.save}
              </button>
            )}
            <button type="button" className={styles.secondary} onClick={close}>
              {closed ? form.close : form.cancel}
            </button>
            {deleteButton}
          </div>
        )}
      </form>
    </dialog>
  );
}
