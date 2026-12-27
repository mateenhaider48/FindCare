import type { Metadata } from "next";
import Link from "next/link";
import { CalendarCheck, HeartPulse, Mail, ShieldCheck, Sparkles, UserRound } from "lucide-react";
import PageHeader from "@/components/app/PageHeader";
import Card from "@/components/ui/Card";
import Input from "@/components/ui/Input";
import { apiGet } from "@/lib/api";
import { formatDay } from "@/lib/format";
import { requireUser } from "@/lib/session";
import { site } from "@/lib/site";
import { initials } from "@/lib/utils";

export const metadata: Metadata = { title: "Settings" };

type Me = { name: string | null; email: string; created_at: string };

const field = "border-white/90 bg-white/60 disabled:cursor-not-allowed disabled:opacity-70";

export default async function SettingsPage() {
  const user = await requireUser();
  const me = await apiGet<Me>("/api/auth/me");
  const name = me?.name || user.name;
  const email = me?.email || user.email || "";

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6 p-4 sm:p-8" style={{ animation: "fcRise .5s ease-out both" }}>
      <PageHeader title="Settings" subtitle="Your FindCare account and health profile." />

      {/* Account: the signed-in patient, from their own record */}
      <Card className="relative overflow-hidden">
        <div aria-hidden className="absolute -top-16 -right-16 size-48 rounded-full bg-sky-soft/60 blur-3xl" />
        <div className="relative flex flex-wrap items-center gap-4">
          <span className="flex size-16 items-center justify-center rounded-3xl bg-gradient-to-br from-primary to-sky-ink text-xl font-bold text-white shadow-[0_14px_30px_-14px_rgb(62_142_222/0.9)]">
            {initials(name) || "P"}
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="truncate text-xl font-bold text-ink capitalize">{name}</h2>
            <p className="truncate text-sm text-muted">{email}</p>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-success-soft px-3 py-1 text-xs font-semibold text-success">
            <ShieldCheck className="size-3.5" />
            Verified account
          </span>
        </div>
        <dl className="relative mt-6 grid gap-3 sm:grid-cols-3">
          {[
            { icon: UserRound, label: "Name", value: name },
            { icon: Mail, label: "Email", value: email },
            {
              icon: CalendarCheck,
              label: "Member since",
              value: me ? formatDay(me.created_at, { day: "numeric", month: "long", year: "numeric" }) : "–",
            },
          ].map(({ icon: Icon, label, value }) => (
            <div key={label} className="glass-soft min-w-0 rounded-2xl p-3.5">
              <dt className="flex items-center gap-1.5 text-xs text-muted">
                <Icon className="size-3.5" />
                {label}
              </dt>
              <dd className="mt-1 truncate text-sm font-semibold text-ink">{value}</dd>
            </div>
          ))}
        </dl>
        <p className="relative mt-4 text-xs text-muted">Your name and email come from your sign-in account.</p>
      </Card>

      {/* Health profile: not stored yet, so it is shown but not editable */}
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-2xl bg-primary-soft text-primary">
              <HeartPulse className="size-5" />
            </span>
            <div>
              <h2 className="font-semibold text-ink">Health profile</h2>
              <p className="text-xs text-muted">Helps your AI doctor give better guidance.</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-white/70 px-3 py-1 text-xs font-semibold text-primary ring-1 ring-white">
            <Sparkles className="size-3.5" />
            Coming soon
          </span>
        </div>
        <fieldset disabled className="mt-5 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="Age" name="age" type="number" placeholder="e.g. 28" className={field} />
            <Input label="Known allergies" name="allergies" placeholder="e.g. penicillin" className={field} />
          </div>
          <Input label="Current medications" name="meds" placeholder="e.g. metformin 500 mg" className={field} />
        </fieldset>
        <p className="mt-4 rounded-2xl bg-white/60 px-4 py-3 text-sm text-slate ring-1 ring-white">
          Saving these isn&apos;t available yet. Until then, mention your age, allergies and medicines to the doctor in the{" "}
          <Link href={site.routes.consultation} className="font-semibold text-primary hover:underline">
            consultation
          </Link>
          .
        </p>
      </Card>
    </div>
  );
}
