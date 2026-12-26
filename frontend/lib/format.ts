// Date formatting for server-rendered pages. FindCare is for Pakistan and the
// stats API counts days in PKT, so dates are shown in that zone everywhere a
// server component renders them (the server's own zone may differ).
export const APP_TIME_ZONE = "Asia/Karachi";

export function formatDay(iso: string, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }) {
  return new Date(iso).toLocaleDateString("en-GB", { timeZone: APP_TIME_ZONE, ...opts });
}

export function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString("en-GB", { timeZone: APP_TIME_ZONE, hour: "2-digit", minute: "2-digit" });
}

/** "just now", "5 min ago", "3 h ago", "yesterday", "4 days ago", or the date. */
export function timeAgo(iso: string, now: number) {
  const minutes = Math.round((now - new Date(iso).getTime()) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  return formatDay(iso, { day: "numeric", month: "short", year: "numeric" });
}

/** A "YYYY-MM-DD" day from the stats API (already in PKT) as "26 Dec". */
export function formatStatDay(day: string, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }) {
  return new Date(`${day}T12:00:00Z`).toLocaleDateString("en-GB", { timeZone: "UTC", ...opts });
}
