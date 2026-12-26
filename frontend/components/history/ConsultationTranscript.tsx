"use client";

import Link from "next/link";
import { Fragment } from "react";
import { ArrowLeft, Download, MessageCircle, ShieldCheck } from "lucide-react";
import DoctorBadge from "@/components/dashboard/DoctorBadge";
import type { Message } from "@/lib/api";
import { doctorFor } from "@/lib/doctors";
import { formatDay, formatTime } from "@/lib/format";
import { site } from "@/lib/site";
import { cn } from "@/lib/utils";

export default function ConsultationTranscript({
  title,
  date,
  messages,
}: {
  title: string;
  date: string | null;
  messages: Message[];
}) {
  // Every doctor who replied, in order of first reply.
  const doctors = [...new Set(messages.filter((m) => m.role === "agent").map((m) => m.specialty ?? null))].map(doctorFor);
  const names = [...new Map(doctors.map((d) => [d.name, d])).values()];

  return (
    <div className="mx-auto w-full max-w-3xl space-y-5 p-4 sm:p-8 print:max-w-none print:p-0" style={{ animation: "fcRise .5s ease-out both" }}>
      <header className="glass rounded-3xl p-5 sm:p-6 print:border-0 print:shadow-none">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            {date && <p className="text-sm text-muted">{formatDay(date, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</p>}
            <h1 className="mt-1 text-2xl font-bold tracking-tight text-ink sm:text-3xl">{title}</h1>
          </div>
          <div className="flex gap-2 print:hidden">
            <Link
              href={site.routes.history}
              className="glass-strong inline-flex h-10 items-center gap-2 rounded-full px-4 text-sm font-semibold text-ink hover:bg-white"
            >
              <ArrowLeft className="size-4" />
              History
            </Link>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex h-10 items-center gap-2 rounded-full bg-primary px-4 text-sm font-semibold text-white shadow-[0_10px_24px_-12px_rgb(62_142_222/0.9)] hover:bg-primary-hover"
            >
              <Download className="size-4" />
              Download PDF
            </button>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {names.map((d) => (
            <span key={d.name} className="inline-flex items-center gap-2 rounded-full bg-white/70 py-1 pr-3 pl-1 text-xs ring-1 ring-white">
              <DoctorBadge doctor={d} className="size-6 rounded-full" />
              <span className="font-semibold text-ink">{d.name}</span>
              <span className="text-muted">{d.field}</span>
            </span>
          ))}
          <span className="inline-flex items-center gap-1 rounded-full bg-white/70 px-3 py-1 text-xs text-slate ring-1 ring-white">
            <MessageCircle className="size-3.5" />
            {messages.length} message{messages.length === 1 ? "" : "s"}
          </span>
        </div>
      </header>

      {messages.length === 0 ? (
        <div className="glass rounded-3xl p-10 text-center text-sm text-slate">This consultation has no messages yet.</div>
      ) : (
        <ul className="glass space-y-5 rounded-3xl p-4 sm:p-6 print:border-0 print:p-0 print:shadow-none">
          {messages.map((m, i) => {
            const isUser = m.role === "user";
            const doc = isUser ? null : doctorFor(m.specialty);
            // A new doctor took over: the GP referred the patient on.
            const previous = messages.slice(0, i).findLast((p) => p.role === "agent");
            const joined = doc && previous && doctorFor(previous.specialty).name !== doc.name;
            return (
              <Fragment key={m.id}>
              {joined && (
                <li className="flex items-center gap-3 py-1 text-[11.5px] font-medium text-primary">
                  <span className="h-px flex-1 bg-gradient-to-r from-transparent to-primary/30" />
                  {doc.name} ({doc.field}) joined the consultation
                  <span className="h-px flex-1 bg-gradient-to-l from-transparent to-primary/30" />
                </li>
              )}
              <li className={cn("flex items-end gap-2.5", isUser ? "justify-end" : "justify-start")}>
                {doc && <DoctorBadge doctor={doc} className="size-8 rounded-full print:hidden" />}
                <div className={cn("flex max-w-[80%] flex-col", isUser ? "items-end" : "items-start")}>
                  <div className="mb-1 flex items-center gap-1.5 px-1 text-[11px] text-muted">
                    <span className="font-medium text-slate">{isUser ? "You" : doc!.name}</span>
                    <span>· {formatTime(m.created_at)}</span>
                  </div>
                  <div
                    className={cn(
                      "rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap",
                      isUser
                        ? "rounded-br-md bg-gradient-to-br from-primary to-primary-hover text-white shadow-[0_10px_24px_-14px_rgb(62_142_222/0.9)]"
                        : "rounded-bl-md bg-white/85 text-ink ring-1 ring-white",
                    )}
                  >
                    {m.content}
                  </div>
                </div>
              </li>
              </Fragment>
            );
          })}
        </ul>
      )}

      <p className="flex items-center justify-center gap-1.5 text-center text-xs text-muted">
        <ShieldCheck className="size-3.5 text-primary" />
        Guidance from an AI doctor. Not a diagnosis. In an emergency call 1122.
      </p>
    </div>
  );
}
