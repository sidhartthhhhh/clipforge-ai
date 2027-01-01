export const MIN_SECONDS = 1;
export const MAX_SECONDS = 60;

export type Selection = { start: number; duration: number };

const round = (seconds: number) => Math.round(seconds * 100) / 100;
/** Round down, so a clip never asks for more than the video holds. */
const floor = (seconds: number) => Math.floor(seconds * 100 + 1e-6) / 100;

/** Move the start. Keep the chosen end if the clip stays valid, otherwise keep the length. */
export function startAt(
  current: Selection,
  time: number,
  total: number,
): Selection {
  const latest = Math.max(0, floor(total) - MIN_SECONDS);
  const start = Math.max(0, Math.min(floor(time), latest));
  const toEnd = round(current.start + current.duration - start);
  const keepsEnd = toEnd >= MIN_SECONDS && toEnd <= MAX_SECONDS;
  const length = keepsEnd ? toEnd : current.duration || MAX_SECONDS;
  return { start, duration: round(Math.min(length, floor(total) - start)) };
}

/** Set the end, or explain why the clip would be too short or too long. */
export function endAt(
  current: Selection,
  time: number,
  total: number,
): Selection | string {
  const duration = round(Math.min(floor(time), floor(total)) - current.start);
  if (duration < MIN_SECONDS)
    return "The end must be at least 1 second after the start.";
  if (duration > MAX_SECONDS)
    return "Clips can be up to 60 seconds. Move the start closer first.";
  return { start: current.start, duration };
}

/** 75.5 becomes 1:15.5 */
export function clock(seconds: number): string {
  const tenths = Math.round(seconds * 10);
  const rest = ((tenths % 600) / 10).toFixed(1).padStart(4, "0");
  return `${Math.floor(tenths / 600)}:${rest}`;
}
