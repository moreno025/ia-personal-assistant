import styles from "./koi.module.css";

export function KoiShape() {
  return (
    <>
      <path
        d="M0 0C10-11 34-12 48-2L66-13 61 1 67 14 48 4C34 12 10 11 0 0Z"
        fill="#fffaf2"
        stroke="#8a5a4a"
        strokeWidth="1.6"
      />
      <path
        d="M8-5C14-10 22-10 25-7 24 0 15 3 8-5ZM33-8C40-7 45-4 47-2 43 4 34 3 33-8Z"
        fill="#dd4b32"
      />
      <path d="M18 8L26 18 30 8ZM18-8L27-17 30-8Z" fill="#fbdccb" />
      <circle cx="6" cy="-2" r="1.6" fill="#222222" />
    </>
  );
}

/** The avatar of the assistant. Whoever shows it says with text what it means. */
export function Koi({ moving = false }: { moving?: boolean }) {
  return (
    <svg
      className={moving ? styles.moving : undefined}
      width="40"
      height="20"
      viewBox="-3 -20 74 40"
      aria-hidden="true"
    >
      <KoiShape />
    </svg>
  );
}
