export type Greeting = "morning" | "afternoon" | "night";

/** The part of the day of an hour of the device, from 0 to 23. */
export function greetingAt(hour: number): Greeting {
  if (hour < 6 || hour >= 20) return "night";
  if (hour < 12) return "morning";
  return "afternoon";
}
