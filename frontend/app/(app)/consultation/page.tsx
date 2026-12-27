import type { Metadata } from "next";
import PageHeader from "@/components/app/PageHeader";
import ConsultationStart from "@/components/app/ConsultationStart";

export const metadata: Metadata = { title: "Consultation" };

export default async function ConsultationPage({ searchParams }: { searchParams: Promise<{ doctor?: string; mode?: string }> }) {
  const { doctor, mode } = await searchParams;
  const voice = mode === "voice";
  return (
    <div className="mx-auto w-full max-w-5xl space-y-6 p-4 sm:p-8">
      <PageHeader
        title={voice ? "Talk to your doctor" : "Start a consultation"}
        subtitle={
          voice
            ? "Speak in Urdu, Roman Urdu or English. The doctor listens, replies out loud, and every turn is saved to your record."
            : "Describe how you feel in your own words. Your AI junior doctor asks follow-ups, checks for red flags and brings in a specialist when needed."
        }
      />
      <ConsultationStart doctorKey={doctor} voiceFirst={voice} />
    </div>
  );
}
