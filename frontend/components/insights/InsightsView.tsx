"use client";

import { useState } from "react";
import {
  CalendarCheck,
  CalendarClock,
  Clock,
  MessageCircle,
  MessagesSquare,
  Stethoscope,
  TrendingUp,
  Users,
} from "lucide-react";
import BarChart from "@/components/charts/BarChart";
import DoctorBadge from "@/components/dashboard/DoctorBadge";
import StatTile from "@/components/dashboard/StatTile";
import Card from "@/components/ui/Card";
import type { Stats } from "@/lib/api";
import { doctorFor } from "@/lib/doctors";
import { formatDay, formatStatDay } from "@/lib/format";
import { cn } from "@/lib/utils";

const METRICS = [
  { key: "consultations", label: "Consultations", unit: "consultation" },
  { key: "messages", label: "Messages", unit: "message" },
] as const;
const RANGES = [7, 14, 30] as const;

const hourLabel = (h: number) => `${h % 12 || 12}${h < 12 ? "am" : "pm"}`;

/** Pill group used for the chart filters (one row above the chart). */
function Segmented<T extends string | number>({
  options,
  value,
  onChange,
  label,
}: {
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
  label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="glass-soft inline-flex rounded-full p-1">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={cn(
            "rounded-full px-3.5 py-1.5 text-xs font-semibold transition-all",
            value === o.value ? "bg-white text-primary shadow-sm" : "text-slate hover:text-ink",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export default function InsightsView({ stats }: { stats: Stats }) {
  const [metric, setMetric] = useState<(typeof METRICS)[number]["key"]>("consultations");
  const [range, setRange] = useState<(typeof RANGES)[number]>(14);

  const m = METRICS.find((x) => x.key === metric)!;
  const days = stats.daily.slice(-range);
  const rangeTotal = days.reduce((sum, d) => sum + d[metric], 0);
  const labelEvery = range === 30 ? 5 : range === 14 ? 2 : 1;

  const peakHour = stats.hours.indexOf(Math.max(...stats.hours));
  const hasHours = stats.hours.some((n) => n > 0);
  const maxSpecialty = stats.specialties[0]?.consultations ?? 1;
  const { totals } = stats;

  const timeline = [
    { icon: CalendarClock, label: "Member since", value: formatDay(stats.member_since, { day: "numeric", month: "long", year: "numeric" }) },
    {
      icon: Stethoscope,
      label: "First consultation",
      value: stats.first_visit ? formatDay(stats.first_visit, { day: "numeric", month: "long", year: "numeric" }) : "Not yet",
    },
    {
      icon: CalendarCheck,
      label: "Last visit",
      value: stats.last_visit ? formatDay(stats.last_visit, { weekday: "short", day: "numeric", month: "long" }) : "Not yet",
    },
    { icon: TrendingUp, label: "Last 30 days", value: `${stats.this_month} consultation${stats.this_month === 1 ? "" : "s"}` },
  ];

  return (
    <div className="space-y-6">
      {/* Headline numbers */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
        <StatTile
          label="Total consultations"
          value={totals.consultations}
          icon={Stethoscope}
          delta={stats.this_week - stats.last_week}
          deltaLabel="vs last week"
          note={`${stats.this_week} this week`}
        />
        <StatTile label="Visits" value={totals.visits} icon={CalendarCheck} note="Days you used FindCare" />
        <StatTile label="Messages sent" value={totals.messages} icon={MessageCircle} note={`${stats.avg_messages_per_consultation} per consultation, both sides`} />
        <StatTile label="Doctor replies" value={totals.replies} icon={MessagesSquare} note="Answers from your AI doctors" />
        <StatTile label="Doctors consulted" value={totals.doctors_consulted} icon={Users} note="Different specialists" />
        <StatTile
          label="Avg. consultation"
          value={stats.avg_duration_minutes === null ? "–" : `${stats.avg_duration_minutes} min`}
          icon={Clock}
          note="First to last message"
        />
      </div>

      {/* Daily activity */}
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="font-semibold text-ink">Daily activity</h2>
            <p className="text-xs text-muted">
              <span className="font-semibold text-ink tabular-nums">{rangeTotal}</span> {m.label.toLowerCase()} in the last {range} days
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Segmented label="Measure" options={METRICS.map((x) => ({ value: x.key, label: x.label }))} value={metric} onChange={setMetric} />
            <Segmented label="Date range" options={RANGES.map((r) => ({ value: r, label: `${r}d` }))} value={range} onChange={setRange} />
          </div>
        </div>
        <div className="mt-6">
          <BarChart
            data={days.map((d, i) => ({
              label: (days.length - 1 - i) % labelEvery === 0 ? formatStatDay(d.date, { day: "numeric", month: range === 7 ? "short" : undefined }) : "",
              value: d[metric],
              title: formatStatDay(d.date, { weekday: "short", day: "numeric", month: "short" }),
            }))}
            unit={m.unit}
            caption={`${m.label} per day, last ${range} days`}
            highlight={days.length - 1}
            height={220}
          />
        </div>
      </Card>

      <div className="grid items-start gap-6 lg:grid-cols-[1.4fr_1fr]">
        {/* Time of day */}
        <Card>
          <h2 className="font-semibold text-ink">When you consult</h2>
          <p className="text-xs text-muted">
            {hasHours ? (
              <>
                Messages by hour of day · busiest around <span className="font-semibold text-ink">{hourLabel(peakHour)}</span>
              </>
            ) : (
              "Messages by hour of day"
            )}
          </p>
          <div className="mt-6">
            <BarChart
              data={stats.hours.map((n, h) => ({
                label: h % 6 === 0 ? hourLabel(h) : "",
                value: n,
                title: `${hourLabel(h)} – ${hourLabel((h + 1) % 24)}`,
              }))}
              unit="message"
              caption="Messages sent by hour of day"
              highlight={hasHours ? peakHour : undefined}
              height={160}
            />
          </div>
        </Card>

        {/* Timeline */}
        <Card>
          <h2 className="font-semibold text-ink">Your FindCare journey</h2>
          <ol className="relative mt-4 space-y-4 before:absolute before:top-2 before:bottom-2 before:left-[17px] before:w-px before:bg-line">
            {timeline.map(({ icon: Icon, label, value }) => (
              <li key={label} className="relative flex items-center gap-3">
                <span className="relative flex size-9 shrink-0 items-center justify-center rounded-xl bg-white text-primary shadow-sm ring-1 ring-line/60">
                  <Icon className="size-4" />
                </span>
                <div>
                  <p className="text-xs text-muted">{label}</p>
                  <p className="text-sm font-semibold text-ink">{value}</p>
                </div>
              </li>
            ))}
          </ol>
        </Card>
      </div>

      {/* Specialties */}
      <Card>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-semibold text-ink">Doctors you consulted</h2>
          <p className="text-xs text-muted">Consultations per specialty</p>
        </div>
        {stats.specialties.length === 0 ? (
          <p className="mt-4 rounded-2xl bg-white/50 p-6 text-center text-sm text-slate">
            Once an AI doctor answers you, the specialties you consulted appear here.
          </p>
        ) : (
          <ul className="mt-5 grid gap-x-8 gap-y-4 md:grid-cols-2">
            {stats.specialties.map((s) => {
              const doc = doctorFor(s.specialty);
              return (
                <li key={s.specialty} className="flex items-center gap-3">
                  <DoctorBadge doctor={doc} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-2">
                      <p className="truncate text-sm font-semibold text-ink">
                        {doc.field} <span className="font-normal text-muted">· {doc.avatar ? doc.name : "AI doctor"}</span>
                      </p>
                      <p className="shrink-0 text-sm font-semibold text-ink tabular-nums">{s.consultations}</p>
                    </div>
                    <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-white/70">
                      <div className="h-full rounded-full bg-primary" style={{ width: `${(s.consultations / maxSpecialty) * 100}%` }} />
                    </div>
                    <p className="mt-1 text-[11px] text-muted">
                      {s.replies} repl{s.replies === 1 ? "y" : "ies"}
                    </p>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
