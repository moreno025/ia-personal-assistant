"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { groupTasks, type Task } from "@/lib/agenda/agenda";
import type { Change } from "@/lib/agenda/client";
import { addDays, describeDay, nameOfDay } from "@/lib/agenda/dates";

import styles from "./day.module.css";
import { OverdueTasks } from "./overdue-tasks";
import { TaskForm } from "./task-form";
import { TaskItem } from "./task-item";
import { useTexts } from "./texts";
import type { AgendaControls } from "./use-agenda";

const GROUPS = ["timed", "untimed", "week"] as const;

type Props = { controls: AgendaControls };

export function Day({ controls }: Props) {
  const texts = useTexts();
  const { state, reload, showDay, change } = controls;
  const { agenda, today, load, notice, expired, saving } = state;
  // A copy of the task: loading the agenda again must not touch the form.
  const [editing, setEditing] = useState<Task | "new" | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const focusCanBeLost = useRef(false);
  const day = state.day ?? today;

  // The task that had the focus can move to another group or disappear.
  useEffect(() => {
    if (!focusCanBeLost.current || saving.length) return;
    focusCanBeLost.current = false;
    if (document.activeElement === document.body) {
      heading.current?.focus({ preventScroll: true });
    }
  }, [agenda, saving]);

  function changeTask(request: Change) {
    if ("id" in request && saving.includes(request.id)) return;
    focusCanBeLost.current = true;
    void change(request);
  }

  const groups = agenda && groupTasks(agenda.tasks);
  const showsToday = state.day === null;

  return (
    <div className={styles.day}>
      <div className={styles.header}>
        <ArrowButton
          label={texts.agenda.previous}
          path="M12 4 6 10l6 6"
          onPress={day ? () => showDay(addDays(day, -1)) : undefined}
        />
        <div aria-live="polite" className={styles.title}>
          <h2 ref={heading} tabIndex={-1}>
            {day && today ? nameOfDay(day, today, texts) : texts.agenda.today}
          </h2>
          <p>{day && today && describeDay(day, today, texts)}</p>
        </div>
        <ArrowButton
          label={texts.agenda.next}
          path="m8 4 6 6-6 6"
          onPress={day ? () => showDay(addDays(day, 1)) : undefined}
        />
      </div>
      <div className={styles.actions}>
        <button
          type="button"
          className={styles.primary}
          disabled={!day}
          onClick={() => setEditing("new")}
        >
          {texts.agenda.add}
        </button>
        {!showsToday && today && (
          <button
            type="button"
            className={styles.secondary}
            onClick={() => {
              heading.current?.focus({ preventScroll: true });
              showDay(today);
            }}
          >
            {texts.agenda.backToToday}
          </button>
        )}
      </div>
      <div
        className={styles.content}
        role="region"
        aria-label={texts.agenda.title}
        tabIndex={0}
      >
        {expired && (
          <div role="alert" className={styles.notice}>
            <p>{texts.agenda.expired}</p>
            <Link href="/login" prefetch={false} className={styles.primary}>
              {texts.agenda.signIn}
            </Link>
          </div>
        )}
        {notice && (
          <p role="alert" className={styles.notice}>
            {texts.agenda.notices[notice]}
          </p>
        )}
        {load === "failed" && !expired && (
          <div role="alert" className={styles.notice}>
            <p>{texts.agenda.loadFailed}</p>
            <button
              type="button"
              className={styles.primary}
              onClick={() => {
                heading.current?.focus({ preventScroll: true });
                void reload();
              }}
            >
              {texts.agenda.loadAgain}
            </button>
          </div>
        )}
        {!agenda && load === "loading" && !expired && (
          <p role="status">{texts.agenda.loading}</p>
        )}
        {agenda && showsToday && agenda.overdue.length > 0 && (
          <OverdueTasks
            tasks={agenda.overdue}
            today={agenda.today}
            saving={saving}
            onOpen={setEditing}
            onChange={changeTask}
          />
        )}
        {agenda?.tasks.length === 0 && <p>{texts.agenda.empty}</p>}
        {groups &&
          GROUPS.map(
            (name) =>
              groups[name].length > 0 && (
                <section key={name} aria-label={texts.agenda.groups[name]}>
                  <h3>{texts.agenda.groups[name]}</h3>
                  <ul className={styles.list}>
                    {groups[name].map((task) => (
                      <li key={task.id}>
                        <TaskItem
                          task={task}
                          saving={saving.includes(task.id)}
                          onOpen={setEditing}
                          onChange={changeTask}
                        />
                      </li>
                    ))}
                  </ul>
                </section>
              ),
          )}
      </div>
      {editing && day && today && (
        <TaskForm
          task={editing === "new" ? null : editing}
          day={day}
          today={today}
          onChange={(request) => {
            focusCanBeLost.current = true;
            return change(request, true);
          }}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  );
}

type ArrowProps = { label: string; path: string; onPress?: () => void };

function ArrowButton({ label, path, onPress }: ArrowProps) {
  return (
    <button
      type="button"
      className={styles.arrow}
      aria-label={label}
      title={label}
      disabled={!onPress}
      onClick={onPress}
    >
      <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
        <path
          d={path}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </button>
  );
}
