import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  CalendarCheck,
  ChevronRight,
  History,
  MessageCircle,
  Mic,
  Phone,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Users,
} from "lucide-react";
import DoctorAvatar from "@/components/brand/DoctorAvatar";
import BarChart from "@/components/charts/BarChart";
import DoctorBadge from "@/components/dashboard/DoctorBadge";
import StatTile from "@/components/dashboard/StatTile";
import { ButtonLink } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import { apiGet, type Stats } from "@/lib/api";
import { JUNIOR_DOCTOR } from "@/lib/consultations";
import { doctorFor } from "@/lib/doctors";
import { formatDay, formatStatDay, timeAgo } from "@/lib/format";
import { requireUser } from "@/lib/session";
import { site } from "@/lib/site";

export const metadata: Metadata = { title: "Dashboard" };

const ACTIVITY_DAYS = 14;

export default async function DashboardPage() {
  const user = await requireUser();
  const stats = await apiGet<Stats>("/api/stats");
  // Server component, rendered per request: "now" is this request's time.
  // eslint-disable-next-line react-hooks/purity
  const now = Date.now();
  const firstName = user.name.split(" ")[0];

  const totals = stats?.totals ?? { consultations: 0, visits: 0, messages: 0, replies: 0, doctors_consulted: 0 };
  const last = stats?.recent[0];
  const lastDoctor = last ? doctorFor(last.specialty) : null;
  const days = (stats?.daily ?? []).slice(-ACTIVITY_DAYS);
  const topSpecialties = (stats?.specialties ?? []).slice(0, 4);
  const topCount = topSpecialties[0]?.consultations ?? 1;

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 p-4 sm:p-8" style={{ animation: "fcRise .5s ease-out both" }}>
      {/* Hero */}
      <section className="glass relative overflow-hidden rounded-[2rem] p-6 sm:p-8">
        <div aria-hidden className="absolute -top-24 right-10 size-80 rounded-full bg-sky-soft/70 blur-3xl" />
        <div aria-hidden className="absolute -bottom-32 -left-10 size-72 rounded-full bg-primary-soft blur-3xl" />
        <div className="relative grid items-center gap-6 lg:grid-cols-[1fr_240px]">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full bg-white/70 px-3 py-1 text-xs font-medium text-slate ring-1 ring-white">
              <span className="size-1.5 rounded-full bg-success" />
              {formatDay(new Date(now).toISOString(), { weekday: "long", day: "numeric", month: "long" })}
            </p>
            <h1 className="mt-4 text-3xl font-bold tracking-tight text-ink sm:text-[40px] sm:leading-[1.1]">
              Assalam o alaikum, <span className="text-primary capitalize">{firstName}</span>
            </h1>
            <p className="mt-3 max-w-xl text-[15px] leading-relaxed text-slate">
              {last && lastDoctor ? (
                <>
                  Your last consultation, <span className="font-semibold text-ink">{last.title || "Consultation"}</span>, was{" "}
                  {timeAgo(last.updated_at, now)} with {lastDoctor.name}. How are you feeling today?
                </>
              ) : (
                <>Describe how you feel in your own words. Your AI junior doctor asks follow-ups, checks for red flags and brings in a specialist when needed.</>
              )}
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <ButtonLink href={site.routes.consultation} size="lg">
                <Stethoscope className="size-4" />
                Start consultation
              </ButtonLink>
              <ButtonLink href={`${site.routes.consultation}?mode=voice`} size="lg" variant="glass">
                <Mic className="size-4 text-primary" />
                Talk by voice
              </ButtonLink>
            </div>
          </div>

          <div className="relative mx-auto hidden w-full max-w-[240px] lg:block">
            <div className="aspect-square overflow-hidden rounded-full bg-[radial-gradient(circle_at_50%_70%,#c3e1ff_0%,#e3f0ff_55%,rgb(255_255_255/0.4)_100%)] px-4 pt-6 ring-8 ring-white/60">
              <DoctorAvatar {...JUNIOR_DOCTOR.avatar} state="listening" label={JUNIOR_DOCTOR.name} />
            </div>
            <div className="glass-strong absolute -bottom-2 left-1/2 flex -translate-x-1/2 items-center gap-2 rounded-full px-3.5 py-1.5 text-xs whitespace-nowrap">
              <span className="size-2 animate-pulse rounded-full bg-success" />
              <span className="font-semibold text-ink">{JUNIOR_DOCTOR.short}</span>
              <span className="text-muted">is ready</span>
            </div>
          </div>
        </div>
      </section>

      {!stats && (
        <p role="status" className="glass rounded-2xl px-4 py-3 text-sm text-slate">
          We couldn&apos;t load your activity right now. Your numbers will appear when the connection is back.
        </p>
      )}

      {/* Headline numbers */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatTile
          label="Consultations"
          value={totals.consultations}
          icon={Stethoscope}
          delta={stats ? stats.this_week - stats.last_week : undefined}
          deltaLabel="vs last week"
          note={stats ? `${stats.this_week} this week` : undefined}
        />
        <StatTile
          label="Visits"
          value={totals.visits}
          icon={CalendarCheck}
          note={stats ? `Days on FindCare · since ${formatDay(stats.member_since, { month: "short", year: "numeric" })}` : undefined}
        />
        <StatTile
          label="Messages sent"
          value={totals.messages}
          icon={MessageCircle}
          note={totals.consultations ? `About ${Math.round(totals.messages / totals.consultations)} per consultation` : "Your side of the chat"}
        />
        <StatTile
          label="Doctors consulted"
          value={totals.doctors_consulted}
          icon={Users}
          note={topSpecialties[0] ? `Most often: ${doctorFor(topSpecialties[0].specialty).field}` : "Specialists you talked to"}
        />
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-[1.6fr_1fr]">
        {/* Activity */}
        <Card>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-semibold text-ink">Your activity</h2>
              <p className="text-xs text-muted">Consultations started, last {ACTIVITY_DAYS} days</p>
            </div>
            <Link href={site.routes.insights} className="flex items-center gap-1 rounded-full bg-white/70 px-3 py-1.5 text-xs font-semibold text-primary ring-1 ring-white hover:bg-white">
              <Sparkles className="size-3.5" />
              All insights
            </Link>
          </div>
          <div className="mt-5">
            <BarChart
              data={days.map((d, i) => ({
                label: i % 2 === days.length % 2 ? "" : formatStatDay(d.date, { day: "numeric" }),
                value: d.consultations,
                title: formatStatDay(d.date, { weekday: "short", day: "numeric", month: "short" }),
              }))}
              unit="consultation"
              caption={`Consultations started per day, last ${ACTIVITY_DAYS} days`}
              highlight={days.length - 1}
            />
          </div>
        </Card>

        {/* Doctors */}
        <Card>
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-ink">Your doctors</h2>
            <Link href={site.routes.doctors} className="text-xs font-semibold text-primary hover:underline">
              Browse all
            </Link>
          </div>
          {topSpecialties.length === 0 ? (
            <p className="mt-6 rounded-2xl bg-white/50 p-5 text-center text-sm text-slate">
              The AI doctors who help you will show up here.
            </p>
          ) : (
            <ul className="mt-4 space-y-3">
              {topSpecialties.map((s) => {
                const doc = doctorFor(s.specialty);
                return (
                  <li key={s.specialty} className="flex items-center gap-3">
                    <DoctorBadge doctor={doc} />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-baseline justify-between gap-2">
                        <p className="truncate text-sm font-semibold text-ink">{doc.name}</p>
                        <p className="shrink-0 text-xs text-muted tabular-nums">
                          {s.consultations} consultation{s.consultations === 1 ? "" : "s"}
                        </p>
                      </div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/70">
                        <div className="h-full rounded-full bg-primary" style={{ width: `${(s.consultations / topCount) * 100}%` }} />
                      </div>
                      <p className="mt-1 text-[11px] text-muted">{doc.field}</p>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-[1.6fr_1fr]">
        {/* Recent consultations */}
        <Card>
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-ink">Recent consultations</h2>
            <Link href={site.routes.history} className="flex items-center gap-1 text-sm font-semibold text-primary hover:underline">
              View all <ArrowRight className="size-4" />
            </Link>
          </div>
          {!stats || stats.recent.length === 0 ? (
            <div className="mt-4 rounded-2xl bg-white/50 p-8 text-center">
              <p className="text-sm text-slate">No consultations yet.</p>
              <ButtonLink href={site.routes.consultation} size="sm" className="mt-3">
                Start your first one
              </ButtonLink>
            </div>
          ) : (
            <ul className="mt-3 space-y-2">
              {stats.recent.map((c) => {
                const doc = doctorFor(c.specialty);
                return (
                  <li key={c.id}>
                    <Link
                      href={`${site.routes.history}/${c.id}`}
                      className="group flex items-center gap-3 rounded-2xl p-2.5 transition-colors hover:bg-white/70"
                    >
                      <DoctorBadge doctor={doc} />
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-ink">{c.title || "Consultation"}</p>
                        <p className="truncate text-xs text-muted">
                          {c.specialty ? doc.name : "Waiting for a reply"} · {timeAgo(c.updated_at, now)}
                        </p>
                      </div>
                      <span className="hidden shrink-0 items-center gap-1 rounded-full bg-white/70 px-2.5 py-1 text-[11px] font-medium text-slate sm:flex">
                        <MessageCircle className="size-3" />
                        {c.messages}
                      </span>
                      <ChevronRight className="size-4 shrink-0 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        {/* Shortcuts and safety */}
        <div className="space-y-4">
          <Card className="p-4">
            <h2 className="px-1 pb-2 font-semibold text-ink">Quick actions</h2>
            <div className="grid grid-cols-2 gap-2">
              {[
                { href: site.routes.consultation, label: "New consultation", icon: Stethoscope },
                { href: `${site.routes.consultation}?mode=voice`, label: "Talk by voice", icon: Mic },
                { href: site.routes.history, label: "History", icon: History },
                { href: site.routes.insights, label: "Insights", icon: Sparkles },
              ].map(({ href, label, icon: Icon }) => (
                <Link
                  key={label}
                  href={href}
                  className="glass-soft group flex flex-col gap-3 rounded-2xl p-3.5 transition-colors hover:bg-white/80"
                >
                  <span className="flex size-9 items-center justify-center rounded-xl bg-primary-soft text-primary transition-colors group-hover:bg-primary group-hover:text-white">
                    <Icon className="size-4" />
                  </span>
                  <span className="text-sm font-semibold text-ink">{label}</span>
                </Link>
              ))}
            </div>
          </Card>

          <div className="glass flex items-start gap-3 rounded-3xl p-4 text-sm">
            <ShieldCheck className="mt-0.5 size-5 shrink-0 text-primary" />
            <p className="text-slate">
              FindCare gives guidance, not a diagnosis. In an emergency{" "}
              <a href="tel:1122" className="inline-flex items-center gap-1 font-semibold text-danger hover:underline">
                <Phone className="size-3.5" />
                call 1122
              </a>
              .
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
