import { cookies } from "next/headers";
import { API_URL, SESSION_COOKIE } from "@/lib/auth";

/**
 * Server-side GET to the backend that forwards the session cookie, so server
 * components can read the signed-in user's data. Returns null on any failure
 * (the caller decides how to render an empty/error state).
 */
export async function apiGet<T>(path: string): Promise<T | null> {
  const cookie = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!cookie) return null;

  try {
    const response = await fetch(`${API_URL}${path}`, {
      headers: { Cookie: `${SESSION_COOKIE}=${cookie}` },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as T;
  } catch {
    return null;
  }
}

export type Conversation = {
  id: number;
  title: string | null;
  created_at: string;
  updated_at: string;
  /** From the list endpoint: messages so far, last doctor, latest message. */
  message_count?: number;
  specialty?: string | null;
  preview?: string | null;
};

export type Message = {
  id: number;
  conversation_id: number;
  role: "user" | "agent";
  content: string;
  /** For agent replies: the specialty of the AI doctor who answered. */
  specialty?: string | null;
  created_at: string;
};

/** GET /api/stats: the signed-in patient's own usage (days in PKT). */
export type Stats = {
  totals: { consultations: number; visits: number; messages: number; replies: number; doctors_consulted: number };
  this_week: number;
  last_week: number;
  this_month: number;
  avg_messages_per_consultation: number;
  avg_duration_minutes: number | null;
  first_visit: string | null;
  last_visit: string | null;
  member_since: string;
  daily: { date: string; consultations: number; messages: number }[];
  hours: number[];
  specialties: { specialty: string; consultations: number; replies: number }[];
  recent: {
    id: number;
    title: string | null;
    created_at: string;
    updated_at: string;
    messages: number;
    specialty: string | null;
  }[];
};
