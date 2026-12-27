"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ChevronRight, MessageCircle, Search, X } from "lucide-react";
import DoctorBadge from "@/components/dashboard/DoctorBadge";
import { ButtonLink } from "@/components/ui/Button";
import type { Conversation } from "@/lib/api";
import { doctorFor } from "@/lib/doctors";
import { formatDay, formatTime } from "@/lib/format";
import { site } from "@/lib/site";

const RANGES = [
  { key: "all", label: "All time", days: Infinity },
  { key: "7", label: "Last 7 days", days: 7 },
  { key: "30", label: "Last 30 days", days: 30 },
  { key: "90", label: "Last 3 months", days: 90 },
] as const;

const control =
  "h-10 rounded-xl border border-white/80 bg-white/70 px-3 text-sm text-ink focus-visible:border-primary focus-visible:outline-2 focus-visible:outline-primary/30";

export default function HistoryList({ conversations }: { conversations: Conversation[] }) {
  const [q, setQ] = useState("");
  const [range, setRange] = useState<(typeof RANGES)[number]["key"]>("all");
  const [doctor, setDoctor] = useState("all");
  // Captured once at mount; the date filter is relative to when the page loaded.
  const [now] = useState(() => Date.now());

  // Only the doctors that appear in this patient's history.
  const doctors = useMemo(() => {
    const seen = new Map<string, string>();
    for (const c of conversations) if (c.specialty) seen.set(c.specialty, doctorFor(c.specialty).field);
    return [...seen].sort((a, b) => a[1].localeCompare(b[1]));
  }, [conversations]);

  const shown = useMemo(() => {
    const days = RANGES.find((r) => r.key === range)!.days;
    const term = q.trim().toLowerCase();
    return conversations.filter((c) => {
      const inRange = days === Infinity || now - new Date(c.created_at).getTime() <= days * 86_400_000;
      const matches = !term || `${c.title ?? ""} ${c.preview ?? ""}`.toLowerCase().includes(term);
      const byDoctor = doctor === "all" || c.specialty === doctor;
      return inRange && matches && byDoctor;
    });
  }, [conversations, q, range, doctor, now]);

  // Month groups, newest first (the list already comes newest first).
  const groups = useMemo(() => {
    const out: { month: string; items: Conversation[] }[] = [];
    for (const c of shown) {
      const month = formatDay(c.updated_at, { month: "long", year: "numeric" });
      if (out.at(-1)?.month !== month) out.push({ month, items: [] });
      out.at(-1)!.items.push(c);
    }
    return out;
  }, [shown]);

  const filtered = q.trim() !== "" || range !== "all" || doctor !== "all";
  const reset = () => {
    setQ("");
    setRange("all");
    setDoctor("all");
  };

  return (
    <div className="space-y-5">
      {/* Filters, one row above the list */}
      <div className="glass-strong sticky top-16 z-10 rounded-2xl p-2.5 lg:top-3">
        <div className="flex flex-wrap items-center gap-2">
          <label className="relative min-w-[200px] flex-1">
            <span className="sr-only">Search consultations</span>
            <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search consultations"
              className={`${control} w-full pl-9 placeholder:text-muted`}
            />
          </label>
          {doctors.length > 1 && (
            <select aria-label="Doctor" value={doctor} onChange={(e) => setDoctor(e.target.value)} className={control}>
              <option value="all">All doctors</option>
              {doctors.map(([specialty, field]) => (
                <option key={specialty} value={specialty}>
                  {field}
                </option>
              ))}
            </select>
          )}
          <select aria-label="Date range" value={range} onChange={(e) => setRange(e.target.value as typeof range)} className={control}>
            {RANGES.map((r) => (
              <option key={r.key} value={r.key}>
                {r.label}
              </option>
            ))}
          </select>
          {filtered && (
            <button type="button" onClick={reset} className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-primary hover:bg-white/70">
              <X className="size-3.5" />
              Clear
            </button>
          )}
        </div>
      </div>

      {conversations.length === 0 ? (
        <div className="glass rounded-3xl p-10 text-center">
          <p className="text-sm text-slate">No consultations yet.</p>
          <ButtonLink href={site.routes.consultation} size="sm" className="mt-3">
            Start your first consultation
          </ButtonLink>
        </div>
      ) : shown.length === 0 ? (
        <div className="glass rounded-3xl p-10 text-center text-sm text-slate">
          No consultations match these filters.{" "}
          <button type="button" onClick={reset} className="font-semibold text-primary hover:underline">
            Clear filters
          </button>
        </div>
      ) : (
        <div className="space-y-6">
          <p className="px-1 text-sm text-muted">
            {shown.length} consultation{shown.length === 1 ? "" : "s"}
          </p>
          {groups.map((g) => (
            <section key={g.month} aria-label={g.month}>
              <h2 className="mb-2.5 px-1 text-xs font-semibold tracking-wider text-muted uppercase">{g.month}</h2>
              <ul className="space-y-2.5">
                {g.items.map((c) => {
                  const doc = doctorFor(c.specialty);
                  return (
                    <li key={c.id}>
                      <Link
                        href={`${site.routes.history}/${c.id}`}
                        className="glass group flex items-center gap-4 rounded-3xl p-3.5 transition-all hover:-translate-y-0.5 hover:bg-white/75 sm:p-4"
                      >
                        <div className="hidden w-12 shrink-0 text-center sm:block">
                          <div className="text-2xl leading-none font-bold text-ink">{formatDay(c.updated_at, { day: "numeric" })}</div>
                          <div className="mt-1 text-[11px] font-medium text-muted uppercase">{formatDay(c.updated_at, { weekday: "short" })}</div>
                        </div>
                        <DoctorBadge doctor={doc} className="size-11" />
                        <div className="min-w-0 flex-1">
                          <div className="flex items-baseline gap-2">
                            <h3 className="truncate font-semibold text-ink">{c.title || "Consultation"}</h3>
                          </div>
                          <p className="mt-0.5 truncate text-xs text-muted">
                            {!c.specialty ? "No reply yet" : doc.avatar ? `${doc.name} · ${doc.field}` : doc.name} ·{" "}
                            <span className="sm:hidden">{formatDay(c.updated_at)} · </span>
                            {formatTime(c.updated_at)}
                          </p>
                          {c.preview && <p className="mt-1 line-clamp-1 text-sm text-slate">{c.preview}</p>}
                        </div>
                        {c.message_count !== undefined && (
                          <span className="hidden shrink-0 items-center gap-1 rounded-full bg-white/70 px-2.5 py-1 text-[11px] font-medium text-slate sm:flex">
                            <MessageCircle className="size-3" />
                            {c.message_count}
                          </span>
                        )}
                        <ChevronRight className="size-5 shrink-0 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
