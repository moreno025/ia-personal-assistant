export type Branch = { path: string; width: number };

export type Blossom = { x: number; y: number; radius: number; light: boolean };

const SEED = 11;
const BLOOM = 0.75;

const round = (value: number) => Math.round(value * 10) / 10;

/** A cherry tree in the coordinates of the landscape, always the same one. */
export function growTree(): { branches: Branch[]; blossoms: Blossom[] } {
  const branches: Branch[] = [];
  const blossoms: Blossom[] = [];

  let state = SEED;
  function random(): number {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  }

  function grow(
    x: number,
    y: number,
    angle: number,
    length: number,
    width: number,
    forks: number,
  ) {
    const endX = x + Math.cos(angle) * length;
    const endY = y + Math.sin(angle) * length;
    const curve = angle + (random() - 0.5) * 0.5;
    const middleX = x + Math.cos(curve) * length * 0.5;
    const middleY = y + Math.sin(curve) * length * 0.5;
    branches.push({
      path: `M${round(x)} ${round(y)}Q${round(middleX)} ${round(middleY)} ${round(endX)} ${round(endY)}`,
      width: round(width),
    });

    if (forks < 3) {
      for (let i = 0; i < 4; i++) {
        const isOpen = random() < BLOOM;
        const blossom = {
          x: round(endX + (random() - 0.5) * 36),
          y: round(endY + (random() - 0.5) * 28),
          radius: round(4 + random() * 7),
          light: random() >= 0.5,
        };
        if (isOpen) blossoms.push(blossom);
      }
    }
    if (forks > 0) {
      const left = angle - 0.28 - random() * 0.35;
      grow(endX, endY, left, length * 0.8, width * 0.68, forks - 1);
      const right = angle + 0.25 + random() * 0.4;
      grow(endX, endY, right, length * 0.78, width * 0.66, forks - 1);
    }
  }

  grow(775, 322, -1.68, 66, 17, 5);
  return { branches, blossoms };
}
