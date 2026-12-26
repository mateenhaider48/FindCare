import type { Metadata } from "next";
import { Stethoscope } from "lucide-react";
import PageHeader from "@/components/app/PageHeader";
import InsightsView from "@/components/insights/InsightsView";
import { ButtonLink } from "@/components/ui/Button";
import { apiGet, type Stats } from "@/lib/api";
import { site } from "@/lib/site";

export const metadata: Metadata = { title: "Insights" };

export default async function InsightsPage() {
  const stats = await apiGet<Stats>("/api/stats");

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 p-4 sm:p-8" style={{ animation: "fcRise .5s ease-out both" }}>
      <PageHeader
        title="Your insights"
        subtitle="Your visits, consultations and the doctors you talked to, all from your own FindCare record."
        action={
          <ButtonLink href={site.routes.consultation}>
            <Stethoscope className="size-4" />
            Start consultation
          </ButtonLink>
        }
      />
      {stats ? (
        <InsightsView stats={stats} />
      ) : (
        <p role="status" className="glass rounded-3xl p-8 text-center text-sm text-slate">
          We couldn&apos;t load your insights right now. Please refresh in a moment.
        </p>
      )}
    </div>
  );
}
