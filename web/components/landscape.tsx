import { growTree } from "@/lib/tree";

import { KoiShape } from "./koi";
import styles from "./landscape.module.css";

const TREE = growTree();

const LILY_PADS = [
  { x: 520, y: 352, radius: 24, flower: true },
  { x: 568, y: 366, radius: 17, flower: false },
  { x: 655, y: 356, radius: 20, flower: true },
  { x: 330, y: 360, radius: 26, flower: false },
  { x: 120, y: 350, radius: 20, flower: true },
];

type Props = { label: string };

export function Landscape({ label }: Props) {
  return (
    <svg
      className={styles.landscape}
      viewBox="0 0 900 400"
      preserveAspectRatio="xMaxYMax slice"
      role="img"
      aria-label={label}
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="var(--sky-top)" />
          <stop offset="1" stopColor="var(--sky-bottom)" />
        </linearGradient>
        <linearGradient id="water" x2="0" y2="1">
          <stop stopColor="var(--water-top)" />
          <stop offset="1" stopColor="var(--water-bottom)" />
        </linearGradient>
      </defs>
      <rect width="900" height="400" fill="url(#sky)" />
      <circle cx="600" cy="118" r="38" fill="var(--sun)" />
      <path
        d="M0 232C90 190 150 206 230 176S370 214 450 188 560 142 622 170 760 226 900 180V310H0Z"
        fill="var(--mountain-far)"
      />
      <path
        d="M0 262C110 226 190 258 290 232S450 262 540 236 700 250 900 226V310H0Z"
        fill="var(--mountain-middle)"
      />
      <path
        d="M0 292C140 270 260 296 420 284S700 290 900 276V312H0Z"
        fill="var(--mountain-near)"
      />
      <rect y="300" width="900" height="100" fill="url(#water)" />
      <path
        d="M60 326h90M260 334h60M420 322h110M560 338h50M200 384h80M440 388h70"
        stroke="var(--card)"
        strokeWidth="2"
        strokeLinecap="round"
        opacity="0.45"
      />
      {LILY_PADS.map(({ x, y, radius, flower }) => (
        <g key={x} transform={`translate(${x} ${y})`}>
          <ellipse rx={radius} ry={radius * 0.36} fill="var(--lily-pad)" />
          {flower && (
            <>
              <path d="M-9-3q1-12 9-15 8 3 9 15z" fill="var(--blossom)" />
              <path d="M-4-3q0-9 4-13 4 4 4 13z" fill="var(--blossom-light)" />
            </>
          )}
        </g>
      ))}
      <path
        d="M660 330C700 304 760 306 900 296V400H730C700 380 720 350 660 330Z"
        fill="var(--mountain-near)"
      />
      <g fill="none" stroke="var(--bark)" strokeLinecap="round">
        {TREE.branches.map(({ path, width }) => (
          <path key={path} d={path} strokeWidth={width} />
        ))}
      </g>
      <g opacity="0.92">
        {TREE.blossoms.map(({ x, y, radius, light }) => (
          <circle
            key={`${x} ${y}`}
            cx={x}
            cy={y}
            r={radius}
            fill={light ? "var(--blossom-light)" : "var(--blossom)"}
          />
        ))}
      </g>
      <g transform="translate(590 384) scale(.95)">
        <g className={styles.koi}>
          <KoiShape />
        </g>
      </g>
    </svg>
  );
}
