import { type ReactNode, useId } from "react";

import styles from "./settings.module.css";

type Props<Value extends string> = {
  label: string;
  options: readonly { value: Value; name: string; icon?: ReactNode }[];
  current: Value;
  saving?: boolean;
  onChoose: (value: Value) => void;
};

/** A group of buttons with one of them pressed. */
export function Choice<Value extends string>({
  label,
  options,
  current,
  saving = false,
  onChoose,
}: Props<Value>) {
  const id = useId();

  return (
    <div role="group" aria-labelledby={id} className={styles.field}>
      <span id={id}>{label}</span>
      <div className={styles.options}>
        {options.map(({ value, name, icon }) => (
          <button
            key={value}
            type="button"
            className={styles.choice}
            aria-pressed={value === current}
            // Not `disabled`, which would lose the focus of the keyboard.
            aria-disabled={saving}
            onClick={() => {
              if (!saving && value !== current) onChoose(value);
            }}
          >
            {icon}
            {name}
          </button>
        ))}
      </div>
    </div>
  );
}
